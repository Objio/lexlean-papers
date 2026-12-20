"""Contraste de los tres predicados experimentales de P4, sección 3.

Modelo sintético de ocho miembros. No incorpora reglas jurídicas adicionales.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass, replace
from itertools import product
from math import comb
from pathlib import Path
from typing import Iterator

SI, NO, AUSENTE = "si", "no", "ausente"
VOTOS = (SI, NO, AUSENTE)
REGLAS = ("umbral", "amplio", "restringido")


def validar_convocatoria(convocatoria: int, presidencia: bool) -> None:
    if type(convocatoria) is not int or convocatoria not in (1, 2):
        raise ValueError("La convocatoria debe ser 1 o 2.")
    if type(presidencia) is not bool:
        raise ValueError("La presidencia presente vota sí (True) o no (False).")


@dataclass(frozen=True, order=True)
class Perfil:
    convocatoria: int
    presidencia: bool
    otros: tuple[str, ...]

    def __post_init__(self) -> None:
        validar_convocatoria(self.convocatoria, self.presidencia)
        if not isinstance(self.otros, tuple) or len(self.otros) != 7:
            raise ValueError("Se requieren siete votos posicionales.")
        if any(v not in VOTOS for v in self.otros):
            raise ValueError("Cada uno de los otros miembros vota sí, no o está ausente.")


@dataclass(frozen=True, order=True)
class Clase:
    convocatoria: int
    presidencia: bool
    si_otros: int
    no_otros: int
    ausentes: int

    def __post_init__(self) -> None:
        validar_convocatoria(self.convocatoria, self.presidencia)
        cantidades = (self.si_otros, self.no_otros, self.ausentes)
        if any(type(x) is not int or x < 0 for x in cantidades) or sum(cantidades) != 7:
            raise ValueError("Las cantidades no presidenciales son enteros no negativos que suman siete.")


@dataclass(frozen=True)
class Resultado:
    presentes: int
    si: int
    no: int
    quorum: bool
    umbral: bool
    amplio: bool
    restringido: bool


def perfiles() -> Iterator[Perfil]:
    for convocatoria, presidencia in product((1, 2), (False, True)):
        for otros in product(VOTOS, repeat=7):
            yield Perfil(convocatoria, presidencia, otros)


def clases() -> Iterator[Clase]:
    for convocatoria, presidencia in product((1, 2), (False, True)):
        for si in range(8):
            for no in range(8 - si):
                yield Clase(convocatoria, presidencia, si, no, 7 - si - no)


def clase_de(p: Perfil) -> Clase:
    return Clase(p.convocatoria, p.presidencia, p.otros.count(SI),
                 p.otros.count(NO), p.otros.count(AUSENTE))


def multiplicidad(c: Clase) -> int:
    """Elige ausentes, después afirmativos entre los otros presentes."""
    return comb(7, c.ausentes) * comb(7 - c.ausentes, c.si_otros)


def evaluar(p: Perfil) -> Resultado:
    """Implementación posicional, usando directamente los votos de cada miembro."""
    presentes = 1 + sum(v != AUSENTE for v in p.otros)
    si = int(p.presidencia) + sum(v == SI for v in p.otros)
    no = int(not p.presidencia) + sum(v == NO for v in p.otros)
    quorum = presentes == 8 if p.convocatoria == 1 else presentes >= 6
    umbral = quorum and si >= 5
    empate_favorable = quorum and si == no and p.presidencia
    return Resultado(presentes, si, no, quorum, umbral,
                     umbral or empate_favorable,
                     umbral or (empate_favorable and presentes == 8))


def evaluar_clase(c: Clase) -> Resultado:
    """Cálculo independiente por cantidades: ausencia y paridad, sin construir perfiles."""
    presentes = 8 - c.ausentes
    favorables = c.si_otros + int(c.presidencia)
    negativos = presentes - favorables
    quorum = c.ausentes == 0 or (c.convocatoria == 2 and c.ausentes <= 2)
    umbral = quorum and favorables >= 5
    empate = c.presidencia and 2 * favorables == presentes
    return Resultado(presentes, favorables, negativos, quorum, umbral,
                     quorum and (favorables >= 5 or empate),
                     quorum and (favorables >= 5 or (empate and not c.ausentes)))


def invertir_presidencia(p: Perfil) -> Perfil:
    return replace(p, presidencia=not p.presidencia)


def intercambiar_presidencia(p: Perfil, indice: int) -> Perfil:
    """Intercambia dos votos opuestos, manteniendo fijos los demás estados."""
    if type(indice) is not int or not 0 <= indice < 7:
        raise ValueError("Índice no presidencial fuera de rango.")
    voto_presidencia = SI if p.presidencia else NO
    contrario = NO if p.presidencia else SI
    if p.otros[indice] != contrario:
        raise ValueError("El intercambio requiere un miembro presente con voto opuesto.")
    otros = list(p.otros)
    otros[indice] = voto_presidencia
    return Perfil(p.convocatoria, not p.presidencia, tuple(otros))


def vecinos_una_posicion(p: Perfil) -> Iterator[Perfil]:
    """Todas las variaciones de un solo votante, sin alterar la convocatoria."""
    yield invertir_presidencia(p)
    for i, actual in enumerate(p.otros):
        for nuevo in VOTOS:
            if nuevo != actual:
                otros = list(p.otros)
                otros[i] = nuevo
                yield Perfil(p.convocatoria, p.presidencia, tuple(otros))


def firma(r: Resultado) -> tuple[bool, bool, bool]:
    return tuple(getattr(r, k) for k in REGLAS)


def discrepancia(r: Resultado) -> bool:
    return r.amplio != r.restringido


def distancia_votos(p: Perfil, q: Perfil) -> int:
    """Número de votos posicionales cambiados; exige la misma convocatoria."""
    if p.convocatoria != q.convocatoria:
        raise ValueError("La distancia no compara convocatorias distintas.")
    return int(p.presidencia != q.presidencia) + sum(a != b for a, b in zip(p.otros, q.otros))


def resumen() -> dict:
    observadas = Counter()
    patrones = Counter()
    totales = Counter()
    resultados = {}
    sin_presidencia = defaultdict(Counter)
    for p in perfiles():
        c, r = clase_de(p), evaluar(p)
        if r != evaluar_clase(c):
            raise RuntimeError("Discrepancia entre los dos métodos de evaluación.")
        observadas[c] += 1
        patrones[firma(r)] += 1
        resultados[p] = r
        for k in ("quorum", *REGLAS):
            totales[k] += getattr(r, k)
        sin_presidencia[(p.convocatoria, r.presentes, r.si)][(p.presidencia, firma(r))] += 1

    ponderadas = Counter()
    filas = []
    for c in clases():
        peso = multiplicidad(c)
        if observadas[c] != peso:
            raise RuntimeError("La multiplicidad combinatoria no reproduce la observada.")
        r = evaluar_clase(c)
        for k in ("quorum", *REGLAS):
            ponderadas[k] += peso * getattr(r, k)
        filas.append({**asdict(c), "multiplicidad": peso, **asdict(r)})
    if ponderadas != totales:
        raise RuntimeError("Los recuentos ponderados no coinciden.")

    flip_reglas = Counter({k: 0 for k in REGLAS})
    flip_discrepancia = 0
    pares_flip = 0
    intercambios = set()
    destinos = set()
    origenes = 0
    minimo_por_origen = Counter()
    for p, r in resultados.items():
        if p.presidencia:
            pares_flip += 1
            otro = resultados[invertir_presidencia(p)]
            for k in REGLAS:
                flip_reglas[k] += getattr(r, k) != getattr(otro, k)
            flip_discrepancia += discrepancia(r) != discrepancia(otro)
        if discrepancia(r):
            origenes += 1
            for vecino in vecinos_una_posicion(p):
                v = resultados[vecino]
                if (v.presentes, v.si) == (r.presentes, r.si):
                    raise RuntimeError("Una variación de un votante conservó indebidamente los totales.")
            distancias = []
            for i, voto in enumerate(p.otros):
                if voto != NO:
                    continue
                destino = intercambiar_presidencia(p, i)
                nuevo = resultados[destino]
                if (nuevo.presentes, nuevo.si, nuevo.no) != (r.presentes, r.si, r.no) or discrepancia(nuevo):
                    raise RuntimeError("El intercambio no conserva totales y elimina la discrepancia.")
                intercambios.add((p, destino))
                destinos.add(destino)
                distancias.append(distancia_votos(p, destino))
            if not distancias:
                raise RuntimeError("Un caso discrepante no tenía intercambio con un opositor.")
            minimo_por_origen[min(distancias)] += 1

    mixtas = {k: 0 for k in REGLAS}
    detalle_mixtas = []
    for (c, p, v), grupo in sorted(sin_presidencia.items()):
        distintas = [k for i, k in enumerate(REGLAS) if len({f[i] for _, f in grupo}) > 1]
        for k in distintas:
            mixtas[k] += 1
        if distintas:
            detalle_mixtas.append({
                "convocatoria": c, "presentes": p, "si": v, "predicados_mixtos": distintas,
                "perfiles_por_presidencia_y_firma": [
                    {"presidencia": b, "firma": list(f), "perfiles": cantidad}
                    for (b, f), cantidad in sorted(grupo.items())
                ],
            })
    return {
        "modelo": "P4.3, ocho miembros, presidencia presente, sin abstención",
        "predicados_en_orden": list(REGLAS),
        "multiplicidades": {
            "perfiles": len(resultados), "clases": len(filas),
            "perfiles_por_predicado": dict(totales),
            "clases_por_predicado": {k: sum(f[k] for f in filas) for k in ("quorum", *REGLAS)},
            "patrones": [{"firma": list(f), "perfiles": n} for f, n in sorted(patrones.items())],
            "diferencias": [
                {"par": [a, b], "perfiles": sum(getattr(r, a) != getattr(r, b) for r in resultados.values()),
                 "clases": sum(f[a] != f[b] for f in filas)}
                for a, b in (("umbral", "amplio"), ("umbral", "restringido"), ("amplio", "restringido"))
            ],
            "clases_discrepantes_amplio_restringido": [f for f in filas if f["amplio"] != f["restringido"]],
            "tabla_clases": filas,
        },
        "variacion_presidencial": {
            "pares_flip": pares_flip, "cambian_predicado": dict(flip_reglas),
            "cambian_discrepancia": flip_discrepancia, "origenes_discrepantes": origenes,
            "aristas_intercambio_dirigidas": len(intercambios), "destinos_distintos": len(destinos),
            "minimo_cambios_con_totales_fijos": min(minimo_por_origen, default=None),
            "origenes_por_distancia_minima": dict(sorted(minimo_por_origen.items())),
        },
        "colapso_sin_identidad": {
            "clases": len(sin_presidencia), "clases_mixtas": mixtas, "detalle_mixtas": detalle_mixtas,
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, help="Escribir JSON determinista en esta ruta.")
    args = parser.parse_args()
    salida = json.dumps(resumen(), ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    if args.out is None:
        print(salida, end="")
    else:
        args.out.write_text(salida, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
