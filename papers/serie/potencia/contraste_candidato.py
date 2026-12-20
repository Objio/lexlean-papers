"""Revisa conteos, cotas y emparejamiento de P5 sin repetir la simulación."""
from functools import lru_cache
import json
import math
from pathlib import Path

from . import candidato as c

ROOT = Path(__file__).resolve().parent
PATH = ROOT / "resultado_candidato.json"
HASH = "27c02a3236a7edf8e6b01b9ec9446d3a6a22c58507713b77f6868d522de51e98"
CODIGO = "4f21479f35ec494839a8223b29617211644518a0739f0b75cf8866f36fc3e1fc"
cota = lru_cache(maxsize=16)(c.calibrar.limite_superior_binomial)


def exigir(ok, etiqueta):
    if not ok:
        raise ValueError(etiqueta)


def numero(x, minimo=None, maximo=None):
    return (type(x) in (int, float) and math.isfinite(x) and
            (minimo is None or x >= minimo) and (maximo is None or x <= maximo))


def igual(a, b, etiqueta):
    exigir(numero(a) and abs(a - b) < 1e-12, etiqueta)


def conteo(valor, n):
    exigir(type(valor) is int and 0 <= valor <= n, "conteo no válido")
    return valor


def leer():
    exigir(c.source_digest(PATH) == HASH, "La referencia de resultados cambió")
    return json.loads(PATH.read_text(encoding="utf-8"))


def _celda(item, escenario, p, n):
    exigir(item["p"] == p and item["scenario"] == escenario, "coordenadas de celda")
    exigir(conteo(item["planned"], n) == n, "denominador")
    validas = conteo(item["valid"], n)
    sin_resultado = conteo(item["inconclusive"], n)
    exigir(validas + sin_resultado == n and validas > 1, "casos válidos")
    exitos = conteo(item["equivalent_count"], validas)
    tasa = exitos/n
    igual(item["equivalence_rate"], tasa, "tasa")
    igual(item["equivalence_mcse"], math.sqrt(tasa*(1-tasa)/n), "error de la tasa")
    for nombre in ("mean_retained_rate", "mean_missing_rate", "mean_valid_retained_score"):
        exigir(numero(item[nombre], 0, 1), nombre)
    for nombre in ("mean_estimated_se", "mean_estimated_se_mcse", "mean_valid_retained_score_mcse",
                   "mean_missing_rate_mcse", "mean_retained_rate_mcse", "bias_from_p_mcse"):
        exigir(numero(item[nombre], 0), nombre)
    igual(item["mean_retained_rate"] + item["mean_missing_rate"], 1., "tasas de retención")
    for tipo in ("retained", "missing"):
        valor = item["mean_" + tipo + "_cells"]
        exigir(numero(valor,0,10240), "lecturas en cada réplica")
        igual(item["mean_" + tipo + "_rate"], valor/10240, "celdas por experimento")
    igual(item["mean_retained_rate_mcse"], item["mean_missing_rate_mcse"], "errores de retención")
    igual(item["bias_from_p_mcse"], item["mean_valid_retained_score_mcse"], "error del sesgo")
    igual(item["bias_from_p"], item["mean_valid_retained_score"] - p, "sesgo")
    if p == .5:
        exigir(conteo(item["center_power_success_count"],n) == exitos, "centro")
        limite = 1-cota(n-exitos,n,.05/9)
        igual(item["exact_cp_lower_simultaneous"], limite, "límite de potencia")
        cumple = limite >= .90
    else:
        errores = exitos + sin_resultado
        exigir(conteo(item["boundary_failure_count"],n) == errores, "frontera")
        limite = cota(errores,n,.05/9)
        igual(item["exact_cp_upper_simultaneous"],limite,"límite de error")
        cumple = limite <= .05
    exigir(item["gate_pass"] is cumple, "decisión por celda")
    return cumple, limite, tasa


def _parejas(block, n):
    pareja = block["paired"]
    exigir(pareja["comparison"]=="heterogeneo_vs_selectivo" and
           conteo(pareja["n_planned"],n)==n, "estructura emparejada")
    x,y = [r["equivalent_count"] for r in block["cells"][1:]]
    solo_x = conteo(pareja["heterogeneo_only"],x)
    solo_y = conteo(pareja["selectivo_only"],y)
    discordantes = conteo(pareja["discordant_total"],n)
    exigir(x-solo_x == y-solo_y and x+solo_y <= n and solo_x+solo_y == discordantes,
           "márgenes y discordancias incompatibles")
    delta = solo_y-solo_x
    igual(pareja["difference_rate_selectivo_minus_heterogeneo"], delta/n, "dirección")
    igual(pareja["difference_mcse"], math.sqrt((discordantes - delta**2/n)/(n*(n-1))),
          "error de las diferencias por pares")


def contrastar(data):
    plan = c.load_plan()
    exigir(data["mode"]=="fixed_candidate_validation" and data["protocol_id"]==plan["protocol_id"],
           "protocolo inesperado")
    exigir(data["plan_sha256"]==c.PLAN_SHA256 and data["source_sha256"]==c.verify_sources(plan)
           and data["candidate_code_sha256"]==CODIGO==c.source_digest(Path(c.__file__)),
           "identidad del programa o del plan")
    exigir(data["human_subjects"] is data["observations_persisted"] is False, "alcance")
    for nombre in ("python_version", "numpy_version"):
        exigir(data[nombre]==plan["runtime"][nombre+"_required"], "versión del entorno")
    n = plan["replicates_per_p"]
    exigir(len(data["blocks"])==3, "bloques")
    fallos, cotas_error, cotas_potencia, centro = [], [], [], []
    inconclusas = 0
    for b,p in zip(data["blocks"],plan["probabilities"]):
        exigir(b["p"]==p and b["seed"]==plan["seed_by_p"][f"{p:.2f}"] and
               conteo(b["planned"],n)==n and len(b["cells"])==3, "composición del bloque")
        for item, scenario in zip(b["cells"],plan["scenarios"]):
            ok, limite, tasa = _celda(item, scenario["id"], p, n)
            inconclusas += item["inconclusive"]
            if not ok:
                fallos.append((scenario["id"],p))
            if p == .5:
                centro.append(tasa)
                cotas_potencia.append(limite)
            else:
                cotas_error.append(limite)
        _parejas(b,n)
    decision = data["acceptance_gate"]
    exigir(len(cotas_error)==decision["boundary_checks"]==6 and
           len(centro)==decision["center_checks"]==3 and
           decision["all_boundary_upper_bounds_le_0_05"] is (max(cotas_error)<=.05) and
           decision["all_center_power_lower_bounds_ge_0_90"] is (min(cotas_potencia)>=.90) and
           decision["candidate_gate_passes"] is (not fallos) and
           decision["recruitment_recommendation"]=="none", "recomendación incompatible")
    return {"celdas":9, "replicas_emparejadas":3*n, "inconclusas":inconclusas,
            "incumplidas":fallos, "cumple":not fallos, "potencia_minima":min(centro),
            "minima_cota_potencia":min(cotas_potencia), "maxima_cota_error":max(cotas_error)}


if __name__=="__main__":
    print(json.dumps(contrastar(leer()), ensure_ascii=False, sort_keys=True))
