"""Exploración y contraste finito de los predicados aritméticos de P4."""
import argparse
import json
from math import comb
from pathlib import Path


METRICAS = (
    "ternas", "quorum", "estricta_sin_quorum", "inclusiva_sin_quorum",
    "inclusiva_sin_quorum_positivos", "diferencias_con_quorum",
)
BUSQUEDA = (1, 32)
RESERVA = (33, 128)
GRANDES = (1_000, 10_000, 100_003, 1_000_000, 10**9, 10**12)


def _entero(n, minimo=0):
    if type(n) is not int or n < minimo:
        raise ValueError(f"Se requiere entero mayor o igual a {minimo}")


def observacion(m):
    """Enumeración exacta de la matrícula; devuelve conteos y mínimos observados."""
    _entero(m, 1)
    conteos = dict.fromkeys(METRICAS, 0)
    minimos = {"presentes": m, "estricto": m, "inclusivo": m}
    for p in range(m + 1):
        q = 2*p > m
        if q:
            minimos["presentes"] = min(minimos["presentes"], p)
        for v in range(p + 1):
            estricto = 3*v > 2*p
            inclusivo = 3*v >= 2*p
            conteos["ternas"] += 1
            conteos["quorum"] += q
            conteos["estricta_sin_quorum"] += estricto and not q
            conteos["inclusiva_sin_quorum"] += inclusivo and not q
            conteos["inclusiva_sin_quorum_positivos"] += inclusivo and not q and p > 0
            conteos["diferencias_con_quorum"] += q and inclusivo and not estricto
            if q and estricto:
                minimos["estricto"] = min(minimos["estricto"], v)
            if q and inclusivo:
                minimos["inclusivo"] = min(minimos["inclusivo"], v)
    return conteos, minimos


def brute_block(desde, hasta):
    """Oráculo de ternas completas; sólo para intervalos de control pequeños."""
    _entero(desde, 1)
    _entero(hasta, desde)
    total = dict.fromkeys(METRICAS, 0)
    for m in range(desde, hasta + 1):
        parcial, _ = observacion(m)
        for k in total:
            total[k] += parcial[k]
    return total


def _suma(n):
    return n*(n+1)//2


def _cuadrados(n):
    return n*(n+1)*(2*n+1)//6


def _suma_pisos(m, d):
    q, r = divmod(m, d)
    return d*q*(q-1)//2 + q*(r+1)


def _perdidas_por_residuos(m, limite):
    """Para p >= 1, sumas de (m+1-2p) ceil(p/3) y (m+1-2p)(floor(p/3)+1)."""
    estricta = 0
    inclusiva = 0
    for residuo in range(3):
        desde = 1 if residuo == 0 else 0
        hasta = (limite-residuo)//3
        if hasta < desde:
            continue
        cantidad = hasta-desde+1
        s1 = _suma(hasta)-_suma(desde-1)
        s2 = _cuadrados(hasta)-_cuadrados(desde-1)
        a = m+1-2*residuo
        # p = 3k+r, peso = a-6k; estricto = k+[r>0]; inclusivo = k+1.
        base = a*s1-6*s2
        peso = a*cantidad-6*s1
        estricta += base + (peso if residuo else 0)
        inclusiva += base+peso
    return estricta, inclusiva


def aggregate(n):
    """Agregado exacto en un número fijo de operaciones aritméticas."""
    _entero(n)
    p = n//2
    # Hay n ternas p=v=0; para p>=1 sin quórum, m recorre 2p..n.
    sin_quorum = n + (n+1)*(_suma(p)+p)-2*(_cuadrados(p)+_suma(p))
    estricta, inclusiva_positiva = _perdidas_por_residuos(n, p)
    total = comb(n+3, 3)-1
    return {
        "ternas": total,
        "quorum": total-sin_quorum,
        "estricta_sin_quorum": estricta,
        "inclusiva_sin_quorum": inclusiva_positiva+n,
        "inclusiva_sin_quorum_positivos": inclusiva_positiva,
        # Diferencia de fases con quórum: p múltiplo de 3 y 2p>m.
        "diferencias_con_quorum": _suma_pisos(n, 3)-_suma_pisos(n, 6),
    }


def aggregate_linear(n):
    """Oráculo independiente por p, con multiplicidades de matrículas y votos."""
    _entero(n)
    total = dict.fromkeys(METRICAS, 0)
    for p in range(n+1):
        matriculas = max(0, n-max(1,p)+1)
        sin_q = max(0, n-max(1,2*p)+1)
        con_q = matriculas-sin_q
        estricto = p-(2*p)//3
        inclusivo = p+1-(2*p+2)//3
        total["ternas"] += matriculas*(p+1)
        total["quorum"] += con_q*(p+1)
        total["estricta_sin_quorum"] += sin_q*estricto
        total["inclusiva_sin_quorum"] += sin_q*inclusivo
        if p:
            total["inclusiva_sin_quorum_positivos"] += sin_q*inclusivo
        if p % 3 == 0:
            total["diferencias_con_quorum"] += con_q
    return total


def minimos_formula(m):
    _entero(m, 1)
    p = m//2+1
    return {"presentes":p, "inclusivo":(2*p+2)//3, "estricto":2*p//3+1}


def _ordenados(valores):
    claves = sorted(valores)
    if not claves or any(type(k) is not int for k in claves) or claves != list(range(claves[0], claves[-1]+1)):
        raise ValueError("La búsqueda requiere una secuencia de enteros consecutivos")
    return claves


def descubrir_periodo(valores, maximo=12):
    """Elige el menor periodo observado con incremento constante y repetición."""
    claves = _ordenados(valores)
    for paso in range(1, maximo+1):
        deltas = [valores[m+paso]-valores[m] for m in claves if m+paso in valores]
        if len(deltas) >= 2*paso and len(set(deltas)) == 1:
            return {"periodo":paso,"incremento":deltas[0],"comparaciones_busqueda":len(deltas)}
    return None


def _niveles(valores, grado):
    niveles = [list(valores)]
    for _ in range(grado):
        niveles.append([b-a for a,b in zip(niveles[-1],niveles[-1][1:])])
    return niveles


def descubrir_crecimiento(valores, max_periodo=6, max_grado=3):
    """Busca un polinomio discreto por clase residual usando diferencias finitas."""
    claves = _ordenados(valores)
    for grado in range(max_grado+1):
        for periodo in range(1, max_periodo+1):
            clases = []
            for r in range(periodo):
                ms = [m for m in claves if m % periodo == r]
                if len(ms) < grado+2:
                    break
                niveles = _niveles([valores[m] for m in ms], grado)
                if len(set(niveles[-1])) != 1:
                    break
                clases.append({"residuo":r,"inicio":ms[0],
                               "coeficientes":[nivel[0] for nivel in niveles]})
            if len(clases) == periodo:
                return {"grado":grado,"periodo":periodo,"clases":clases}
    return None


def predecir(modelo, m):
    """Newton discreto por residuo; extrapolación entera de la búsqueda."""
    _entero(m, 1)
    periodo = modelo["periodo"]
    clase = next(c for c in modelo["clases"] if c["residuo"] == m % periodo)
    k = (m-clase["inicio"])//periodo
    if k < 0:
        raise ValueError("Predicción anterior a la primera observación")
    return sum(c*comb(k,j) for j,c in enumerate(clase["coeficientes"]) if j <= k)


def _observaciones_busqueda():
    series = {k:{} for k in METRICAS}
    minimos = {k:{} for k in ("presentes","estricto","inclusivo")}
    total = dict.fromkeys(METRICAS, 0)
    for m in range(BUSQUEDA[0], BUSQUEDA[1]+1):
        conteos, minimos_m = observacion(m)
        for k, valor in conteos.items():
            total[k] += valor
            series[k][m] = total[k]
        for k, valor in minimos_m.items():
            minimos[k][m] = valor
    return total, series, minimos


def controles_negativos():
    m,p,v = 32,16,16
    omitido = {"m":m,"p":p,"v":v}
    m2,p2,v2 = 32,18,12
    incorrecto_periodo = next((m for m in range(RESERVA[0],RESERVA[1]-4)
                                if minimos_formula(m+5)["estricto"] != minimos_formula(m)["estricto"]+2),None)
    # Ajuste cuadrático deliberadamente insuficiente a los tres primeros totales.
    niveles = _niveles([aggregate(m)["ternas"] for m in (1,2,3)], 2)
    cuadratico = {"periodo":1,"clases":[{"residuo":0,"inicio":1,"coeficientes":[n[0] for n in niveles]}]}
    pred = predecir(cuadratico,RESERVA[0])
    real = aggregate(RESERVA[0])["ternas"]
    return [
        {"nombre":"omitir_quorum","rechazado":not (2*p>m) and 3*v>2*p,
         "testigo":omitido,"quorum":2*p>m,"estricto":3*v>2*p,"inclusivo":3*v>=2*p},
        {"nombre":"confundir_fases","rechazado":2*p2>m2 and 3*v2==2*p2,
         "testigo":{"m":m2,"p":p2,"v":v2},"estricto":3*v2>2*p2,"inclusivo":3*v2>=2*p2},
        {"nombre":"quorum_inclusivo_mutado","rechazado":2*17>=34 and not 2*17>34,
         "testigo":{"m":34,"p":17,"v":17}},
        {"nombre":"tratar_cero_presentes_como_votacion","rechazado":aggregate(32)["inclusiva_sin_quorum"]-aggregate(32)["inclusiva_sin_quorum_positivos"]==32,
         "testigo":{"m":1,"p":0,"v":0},"fraccion_v_p":None,"inclusivo_algebraico":True,"quorum":False},
        {"nombre":"periodo_5_incremento_2","rechazado":incorrecto_periodo is not None,
         "testigo_m":incorrecto_periodo,"intervalo":list(RESERVA),
         "observado":minimos_formula(incorrecto_periodo+5)["estricto"]-minimos_formula(incorrecto_periodo)["estricto"] if incorrecto_periodo is not None else None},
        {"nombre":"crecimiento_cuadratico_del_total","rechazado":pred!=real,
         "testigo_m":RESERVA[0],"prediccion":pred,"observado":real},
    ]


def informe():
    total, series, minimos = _observaciones_busqueda()
    periodos={k:descubrir_periodo(v) for k,v in minimos.items()}
    modelos={k:descubrir_crecimiento(v) for k,v in series.items()}
    fallos_busqueda=[m for m in range(BUSQUEDA[0],BUSQUEDA[1]+1)
                     if aggregate(m) != {k:series[k][m] for k in METRICAS}
                     or minimos_formula(m) != {k:minimos[k][m] for k in minimos}]
    fallos_reserva=[]
    for m in range(RESERVA[0],RESERVA[1]+1):
        real=aggregate(m)
        for k, modelo in modelos.items():
            if modelo is None or predecir(modelo,m)!=real[k]:
                fallos_reserva.append({"m":m,"metrica":k})
        for k, periodo in periodos.items():
            if periodo is None:
                fallos_reserva.append({"m":m,"minimo":k})
                continue
            paso=periodo["periodo"]
            if m+paso<=RESERVA[1] and minimos_formula(m+paso)[k]-minimos_formula(m)[k]!=periodo["incremento"]:
                fallos_reserva.append({"m":m,"minimo":k})
    bruto=dict.fromkeys(METRICAS,0)
    fallos_minimos_brutos=[]
    for m in range(RESERVA[0],65):
        conteos, minimos_brutos=observacion(m)
        for k in METRICAS:
            bruto[k] += conteos[k]
        if minimos_brutos != minimos_formula(m):
            fallos_minimos_brutos.append(m)
    prefijo_64, prefijo_32=aggregate(64),aggregate(32)
    rapido={k:prefijo_64[k]-prefijo_32[k] for k in METRICAS}
    # Contraste lineal en un tamaño fuera del dominio enumerado.
    lineal=aggregate_linear(100_003)==aggregate(100_003)
    extrapolaciones=[]
    for m in GRANDES:
        real=aggregate(m)
        crecimiento_ok=all(modelos[k] is not None and predecir(modelos[k],m)==real[k] for k in METRICAS)
        periodos_ok=all(periodo is not None and
                        all(minimos_formula(m+r+periodo["periodo"])[k]-minimos_formula(m+r)[k]==periodo["incremento"] for r in range(6))
                        for k,periodo in periodos.items())
        extrapolaciones.append({"m":m,"conteos_decimales":{k:str(v) for k,v in real.items()},
                                "crecimiento_coincide":crecimiento_ok,"periodos_coinciden":periodos_ok})
    negativos=controles_negativos()
    validado=not fallos_busqueda and not fallos_reserva and bruto==rapido and not fallos_minimos_brutos and lineal and all(
        x["crecimiento_coincide"] and x["periodos_coinciden"] for x in extrapolaciones) and all(x["rechazado"] for x in negativos)
    return {
        "formato":"lexlean.conjeturas-quorum/1",
        "validado_finito":validado,
        "alcance":"Contraste de un modelo aritmético sintético. Exploración posterior a P4, con separación computacional; sin pretensión de preregistro ni de evidencia jurisdiccional.",
        "dominio":{"m":"entero positivo","p":"0 <= p <= m","v":"0 <= v <= p","quorum":"2p > m",
                   "estricto":"3v > 2p","inclusivo":"3v >= 2p"},
        "exploracion":{"dominio_m":list(BUSQUEDA),"conteos":total,"periodos_minimos":periodos,
                       "modelos_crecimiento":modelos,"fallos_contraste":fallos_busqueda,
                       "minimos":[{"m":m,**{k:minimos[k][m] for k in minimos}} for m in range(BUSQUEDA[0],BUSQUEDA[1]+1)]},
        "reserva":{"dominio_m":list(RESERVA),"fallos":fallos_reserva,
                   "bloque_bruto":{"dominio_m":[33,64],"conteos":bruto,"coincide_agregado":bruto==rapido,
                                   "minimos_coinciden":not fallos_minimos_brutos,"fallos_minimos":fallos_minimos_brutos},
                   "oraculo_lineal":{"m":100_003,"coincide_agregado":lineal},
                   "extrapolaciones":extrapolaciones},
        "controles_negativos":negativos,
        "formal":{"ruta":"../formal/Quorum.lean","teoremas":["periodoInclusivo","periodoEstricto","alcanzaInclusivo","alcanzaEstricto"],
                  "compilado_en_este_ensayo":False,
                  "limite":"La fuente existente formaliza los mínimos y su periodo +6/+2; la evidencia de crecimiento agregado en este informe es finita."},
    }


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path)
    args=parser.parse_args()
    resultado=informe()
    data=json.dumps(resultado, ensure_ascii=False, sort_keys=True, indent=2)+"\n"
    if args.out is None:
        print(data,end="")
    else:
        with args.out.open("x",encoding="utf-8",newline="\n") as out:
            out.write(data)
    return 0 if resultado["validado_finito"] else 1


if __name__=="__main__":
    raise SystemExit(main())
