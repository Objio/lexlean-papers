"""Sensibilidad sintética exploratoria; no dimensiona un ensayo confirmatorio."""
from dataclasses import asdict, dataclass, replace
from collections import defaultdict
from statistics import NormalDist
import argparse
import json
import math
import platform
import random

NORMAL = NormalDist()


@dataclass(frozen=True)
class Config:
    familias: int = 30
    cuestiones: int = 2
    lectores: int = 12
    probabilidad: float = 0.5
    margen: float = 0.10
    alpha: float = 0.05
    rho_familia: float = 0.10
    rho_lector: float = 0.10
    perdida: float = 0.05
    repeticiones: int = 500
    semilla: int = 2026

    def validar(self):
        for key in ("familias", "cuestiones", "lectores", "repeticiones", "semilla"):
            if type(getattr(self, key)) is not int:
                raise ValueError(key + " debe ser entero")
        if self.familias < 2 or self.lectores < 2 or self.cuestiones < 1 or self.repeticiones < 1:
            raise ValueError("Se requieren al menos dos familias y dos lectores")
        vals = (self.probabilidad, self.margen, self.alpha, self.rho_familia, self.rho_lector, self.perdida)
        if not all(math.isfinite(x) for x in vals):
            raise ValueError("Parámetros no finitos")
        if not 0 < self.probabilidad < 1 or not 0 < self.margen < 0.5 or not 0 < self.alpha < 0.5:
            raise ValueError("Probabilidad, margen o alpha inválidos")
        if min(self.rho_familia, self.rho_lector) < 0 or self.rho_familia + self.rho_lector > 1:
            raise ValueError("Correlaciones latentes deben ser no negativas y sumar como máximo 1")
        if not 0 <= self.perdida <= 1:
            raise ValueError("Pérdida fuera de [0,1]")
        return self


def decision_tost(media, se, margen, alpha):
    if not all(math.isfinite(x) for x in (media, se, margen, alpha)) or se < 0 or not 0 < alpha < .5 or not 0 < margen < .5:
        raise ValueError("Parámetros del contraste inválidos")
    z = NORMAL.inv_cdf(1 - alpha)
    return media - z * se > .5 - margen and media + z * se < .5 + margen


def generar(cfg, semilla):
    cfg.validar()
    rng = random.Random(semilla)
    family = [rng.gauss(0, 1) for _ in range(cfg.familias)]
    reader = [rng.gauss(0, 1) for _ in range(cfg.lectores)]
    residual = math.sqrt(1 - cfg.rho_familia - cfg.rho_lector)
    threshold = NORMAL.inv_cdf(cfg.probabilidad)
    data = []
    for f in range(cfg.familias):
        for _ in range(cfg.cuestiones):
            for r in range(cfg.lectores):
                # Pérdida por observación completamente aleatoria, no modela sesgos de selección.
                if rng.random() < cfg.perdida:
                    continue
                latent = math.sqrt(cfg.rho_familia) * family[f] + math.sqrt(cfg.rho_lector) * reader[r] + residual * rng.gauss(0, 1)
                data.append((f, r, int(latent < threshold)))
    return data


def analizar(data, margen, alpha):
    if not 0 < margen < .5 or not 0 < alpha < .5:
        raise ValueError("Margen o alpha inválidos")
    if any(len(row) != 3 or row[2] not in (0, 1) for row in data):
        raise ValueError("Cada observación debe ser familia, lector, respuesta binaria")
    n = len(data)
    result = {"equivalente": None, "motivo": None, "n": n, "p": None, "se": None, "efecto_diseno": None}
    if not n:
        result["motivo"] = "sin_observaciones"
        return result
    p = sum(row[2] for row in data) / n
    groups = [defaultdict(float), defaultdict(float), defaultdict(float)]
    for f, r, y in data:
        residual = y - p
        groups[0][f] += residual
        groups[1][r] += residual
        groups[2][(f, r)] += residual
    counts = [len(g) for g in groups]
    result.update(p=p, familias_observadas=counts[0], lectores_observados=counts[1])
    if min(counts) < 2:
        result["motivo"] = "conglomerados_insuficientes"
        return result
    # Sandwich por inclusión-exclusión con corrección G/(G-1) por dimensión.
    parts = [len(g) / (len(g) - 1) * sum(x * x for x in g.values()) for g in groups]
    variance = (parts[0] + parts[1] - parts[2]) / (n * n)
    if variance <= 0 or not math.isfinite(variance):
        result["motivo"] = "varianza_no_positiva"
        return result
    se = math.sqrt(variance)
    naive = p * (1 - p) / n
    result.update(se=se, efecto_diseno=variance / naive if naive > 0 else None,
                  equivalente=decision_tost(p, se, margen, alpha))
    return result


def wilson(k, n, alpha=0.05):
    if type(k) is not int or type(n) is not int or not 0 <= k <= n or n < 1 or not 0 < alpha < .5:
        raise ValueError("Conteo o nivel inválido")
    p = k / n
    z = NORMAL.inv_cdf(1 - alpha / 2)
    d = 1 + z * z / n
    center = (p + z * z / (2 * n)) / d
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (0.0 if k == 0 else max(0.0, center - half),
            1.0 if k == n else min(1.0, center + half))


def simular(cfg):
    cfg.validar()
    rng = random.Random(cfg.semilla)
    accepted = invalid = 0
    reasons = defaultdict(int)
    observed, effects = [], []
    for _ in range(cfg.repeticiones):
        sample = generar(cfg, rng.getrandbits(64))
        analysis = analizar(sample, cfg.margen, cfg.alpha)
        observed.append(analysis["n"])
        if analysis["equivalente"] is None:
            invalid += 1
            reasons[analysis["motivo"]] += 1
        else:
            accepted += int(analysis["equivalente"])
            if analysis["efecto_diseno"] is not None:
                effects.append(analysis["efecto_diseno"])
    # Ensayos inconclusos permanecen en el denominador, nunca se descartan silenciosamente.
    p = accepted / cfg.repeticiones
    return {
        "estado": "solo_piloto_sintetico_no_confirmatorio",
        "version_simulador": "0.1.0",
        "version_python": platform.python_version(),
        "supuestos": asdict(cfg),
        "modelo": "probit_cruzado_familia_lector; correlaciones_latentes; perdida_independiente_por_observacion",
        "analisis": "media_binaria_sandwich_bidireccional_inclusion_exclusion_z_tost",
        "aceptaciones": accepted, "inconclusas": invalid, "motivos_inconclusos": dict(sorted(reasons.items())),
        "tasa_declaracion_equivalencia": p, "error_monte_carlo": math.sqrt(p * (1 - p) / cfg.repeticiones),
        "intervalo_mc_95_wilson": list(wilson(accepted, cfg.repeticiones)),
        "n_observaciones_medio": sum(observed) / len(observed),
        "efecto_diseno_medio_condicional_varianza_positiva": sum(effects) / len(effects) if effects else None,
        "advertencia": "No demuestra control de error ni fija muestra; correlaciones son latentes, pérdidas MCAR y z/sandwich requieren calibración.",
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--familias", type=int, nargs="+", default=[20, 40, 80])
    parser.add_argument("--cuestiones", type=int, default=2)
    parser.add_argument("--lectores", type=int, default=12)
    parser.add_argument("--probabilidad", type=float, default=.5)
    parser.add_argument("--margen", type=float, default=.1)
    parser.add_argument("--alpha", type=float, default=.05)
    parser.add_argument("--rho-familia", type=float, default=.1)
    parser.add_argument("--rho-lector", type=float, default=.1)
    parser.add_argument("--perdida", type=float, default=.05)
    parser.add_argument("--repeticiones", type=int, default=500)
    parser.add_argument("--semilla", type=int, default=2026)
    args = parser.parse_args(argv)
    base = Config(cuestiones=args.cuestiones, lectores=args.lectores, probabilidad=args.probabilidad,
                  margen=args.margen, alpha=args.alpha, rho_familia=args.rho_familia,
                  rho_lector=args.rho_lector, perdida=args.perdida, repeticiones=args.repeticiones, semilla=args.semilla)
    try:
        curve = [simular(replace(base, familias=f, semilla=args.semilla + i)) for i, f in enumerate(args.familias)]
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps({"curva": curve}, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
