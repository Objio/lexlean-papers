"""Frontera de decisiones por totales. No presupone una distribución de casos reales."""
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import product
import json
from pathlib import Path

import consejo as c


def comprobar(regla, completa):
    if regla not in c.REGLAS or type(completa) is not bool:
        raise ValueError("Predicado u observación desconocida")


def observar(p, completa):
    presentes = 8 - p.otros.count(c.AUSENTE)
    votos = p.otros.count(c.SI) + int(p.presidencia)
    clave = (p.convocatoria, presentes, votos)
    return clave + (p.presidencia,) if completa else clave


def agrupar(regla, completa):
    """Por observación, cuántos perfiles exigen rechazar y cuántos admitir."""
    comprobar(regla, completa)
    grupos = defaultdict(Counter)
    for p in c.perfiles():
        grupos[observar(p, completa)][getattr(c.evaluar(p), regla)] += 1
    return {k: (g[False], g[True]) for k, g in sorted(grupos.items())}


def frontera(grupos):
    """Conserva un testigo por vector no dominado (abstenciones, errores).

    Tras fijar las primeras k respuestas, las opciones para las observaciones
    restantes no dependen de las anteriores. Extender dos prefijos con las
    mismas respuestas suma los mismos costes. Si uno domina, sigue dominando.
    """
    if not grupos:
        raise ValueError("Falta el dominio")
    politicas = {(0, 0): {}}
    for clave, (neg, pos) in sorted(grupos.items()):
        if not all(type(x) is int and x >= 0 for x in (neg, pos)) or not (neg + pos):
            raise ValueError("Se esperaban multiplicidades naturales de un grupo no vacío")
        candidatos = {}
        for (a, e), anterior in politicas.items():
            for respuesta, da, de in ((False, 0, pos), (True, 0, neg), (None, neg + pos, 0)):
                candidatos.setdefault((a + da, e + de), {**anterior, clave: respuesta})
        politicas = {}
        mejor = None
        for punto in sorted(candidatos):
            if mejor is None or punto[1] < mejor:
                politicas[punto] = candidatos[punto]
                mejor = punto[1]
    return politicas


def reproducir(regla, completa, politica):
    """Evalúa una política fija sobre todas las asignaciones nominales."""
    comprobar(regla, completa)
    if not isinstance(politica, dict) or not all(v is None or type(v) is bool for v in politica.values()):
        raise ValueError("Acción fuera del dominio")
    a = e = 0
    usadas = set()
    for p in c.perfiles():
        llave = observar(p, completa)
        if llave not in politica:
            raise ValueError("Observación sin respuesta")
        usadas.add(llave)
        accion = politica[llave]
        if accion is None:
            a += 1
        elif accion != getattr(c.evaluar(p), regla):
            e += 1
    if usadas != politica.keys():
        raise ValueError("Respuesta fuera del dominio")
    return a, e


def por_clases(regla, completa):
    """Segundo camino. Pondera las clases sin enumerar asignaciones individuales."""
    comprobar(regla, completa)
    distintos = defaultdict(lambda: [0, 0])
    for g in c.clases():
        valor = c.evaluar_clase(g)
        clave = (g.convocatoria, valor.presentes, valor.si)
        if completa:
            clave += (g.presidencia,)
        distintos[clave][int(getattr(valor, regla))] += c.multiplicidad(g)
    mixtos = [(neg, pos) for neg, pos in distintos.values() if neg and pos]
    # En una clase pura hay una decisión correcta sin abstención ni error.
    puntos = set()
    for acciones in product((False, True, None), repeat=len(mixtos)):
        costes = [(m+n, 0) if r is None else (0, m if r else n)
                  for r, (m, n) in zip(acciones, mixtos)]
        puntos.add((sum(a for a, _ in costes), sum(e for _, e in costes)))
    optimos = sorted((a, e) for a, e in puntos if not any(
        u <= a and v <= e and (u < a or v < e) for u, v in puntos
    ))
    return {k: tuple(p) for k, p in distintos.items()}, optimos


def resumen_coste():
    ruta = Path(__file__).resolve().parents[1] / "plan/desempate-v1.json"
    resultado = {
        "protocolo": "lexleanrd.desempate/1",
        "plan_sha256": sha256(ruta.read_bytes()).hexdigest(),
        "peso": "Una unidad por asignación individual y convocatoria",
        "unidad": "Perfil sintético",
        "decisor": "Una acción determinista por observación",
        "testigo": "En grupos puros se elige el resultado común. En los mixtos se usa la acción indicada.",
        "experimentos": [],
    }
    for regla in c.REGLAS:
        for completa in (False, True):
            grupos = agrupar(regla, completa)
            politicas = frontera(grupos)
            cuenta, replica = por_clases(regla, completa)
            if cuenta != grupos or replica != list(politicas):
                raise ValueError("Difieren la enumeración y el recuento por clases")
            mixtas = [k for k, (m, n) in grupos.items() if m and n]
            puntos = []
            for punto, decisiones in politicas.items():
                if reproducir(regla, completa, decisiones) != punto:
                    raise ValueError("El testigo no alcanza la cota")
                if any(decisiones[k] is not bool(n) for k, (m,n) in grupos.items() if not (m and n)):
                    raise ValueError("No se puede abreviar el testigo en los grupos puros")
                puntos.append({
                    "abstenciones": punto[0], "errores": punto[1],
                    "acciones_mixtas": [
                        {True:"admitir",False:"rechazar",None:"abstenerse"}[decisiones[k]]
                        for k in mixtas
                    ],
                })
            resultado["experimentos"].append({
                "predicado": regla, "voto_presidencial_observado": completa,
                "observaciones": len(grupos), "perfiles": sum(sum(x) for x in grupos.values()),
                "mixtas": [{"observacion": list(k), "negativos": grupos[k][0], "positivos": grupos[k][1]}
                           for k in mixtas],
                "frontera": puntos,
                "minimo_doble_error_mas_abstenciones": min(a + 2*e for a, e in politicas),
            })
    return resultado


if __name__ == "__main__":
    print(json.dumps(resumen_coste(),ensure_ascii=False,sort_keys=True,indent=2))
