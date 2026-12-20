"""Calibración independiente y acotada para el TOST del piloto sintético.

El módulo implementa el mismo DGP y sandwich de dos vías por lotes NumPy.
No lee ni persiste observaciones; sólo acumula estadísticos y contadores.
"""
from __future__ import annotations

from dataclasses import dataclass
import argparse
import hashlib
import json
import math
from pathlib import Path
from statistics import NormalDist
from typing import Iterable

try:
    import numpy as np
except ModuleNotFoundError as exc:
    if exc.name != "numpy":
        raise
    np = None


@dataclass(frozen=True)
class ConfigPlan:
    familias: int = 40
    cuestiones: int = 2
    lectores: int = 12
    margen_inferior: float = 0.40
    margen_superior: float = 0.60
    alpha: float = 0.05
    tasa_objetivo_entrenamiento: float = 0.035
    entrenamiento_por_celda: int = 10_000
    validacion_por_celda: int = 20_000
    alpha_familiar: float = 0.05
    celdas_limite_familiar: int = 6
    lote: int = 64
    escenarios: tuple = (
        ("base", 0.10, 0.10, 0.05),
        ("reader_rho_020", 0.10, 0.20, 0.05),
        ("loss_010", 0.10, 0.10, 0.10),
    )
    semilla_entrenamiento_base: int = 8_102_026
    semilla_validacion_base: int = 9_102_026

    def validar(self):
        if (self.familias, self.cuestiones, self.lectores) != (40, 2, 12):
            raise ValueError("El diseño debe conservar 40x2x12")
        if self.margen_inferior != 0.40 or self.margen_superior != 0.60 or self.alpha != 0.05:
            raise ValueError("No se permite cambiar hipótesis, margen o alpha")
        if self.entrenamiento_por_celda != 10000 or self.validacion_por_celda != 20000:
            raise ValueError("Tamaños de fase fuera del plan congelado")
        if self.celdas_limite_familiar != 2 * len(self.escenarios):
            raise ValueError("Bonferroni debe cubrir las dos fronteras por escenario")
        if not 0 < self.tasa_objetivo_entrenamiento < self.alpha:
            raise ValueError("La tasa de entrenamiento debe quedar debajo de alpha")
        if self.lote < 1 or self.lote > 256:
            raise ValueError("Lote debe estar entre 1 y 256")
        if len({row[0] for row in self.escenarios}) != len(self.escenarios):
            raise ValueError("Nombres de escenarios duplicados")
        for _, rf, rr, loss in self.escenarios:
            if rf < 0 or rr < 0 or rf + rr > 1 or not 0 <= loss < 1:
                raise ValueError("Parámetros de escenario inválidos")
        seeds = [self.semilla(phase, si, pi) for phase, n in (("training", 2), ("validation", 3))
                 for si in range(len(self.escenarios)) for pi in range(n)]
        if len(set(seeds)) != len(seeds) or 2026 in seeds:
            raise ValueError("Reutilización de una semilla del piloto o de otra celda")
        return self

    def semilla(self, fase: str, indice_escenario: int, indice_p: int) -> int:
        if fase == "training":
            base = self.semilla_entrenamiento_base
        elif fase == "validation":
            base = self.semilla_validacion_base
        else:
            raise ValueError("Fase debe ser training o validation")
        return base + 1000 * indice_escenario + 10 * indice_p


def decision(media: float, se: float, inferior: float, superior: float, critico: float) -> bool:
    media_a, se_a = np.asarray(media), np.asarray(se)
    if (not np.all(np.isfinite(media_a)) or not np.all(np.isfinite(se_a)) or
            np.any(se_a < 0) or not math.isfinite(inferior) or not math.isfinite(superior) or
            not math.isfinite(critico) or critico < 0 or inferior >= superior):
        raise ValueError("Entradas inválidas para la decisión")
    result = (se_a > 0) & (media_a - critico * se_a > inferior) & (media_a + critico * se_a < superior)
    return bool(result) if result.ndim == 0 else result


def umbral_comun(stats_por_celda: dict, target_rate: float) -> float:
    if not stats_por_celda or not 0 < target_rate < 1:
        raise ValueError("Se requieren celdas y tasa objetivo válida")
    thresholds = []
    for key, values in sorted(stats_por_celda.items(), key=lambda item: str(item[0])):
        arr = np.asarray(values, dtype=float)
        if arr.ndim != 1 or arr.size < 1 or not np.all(np.isfinite(arr)):
            raise ValueError(f"Estadísticos inválidos en {key}")
        # Orden estadístico ceil((1-r)(B+1)); la decisión posterior usa >.
        rank = min(arr.size, int(math.ceil((1 - target_rate) * (arr.size + 1))))
        thresholds.append(float(np.partition(arr, rank - 1)[rank - 1]))
    return max(thresholds)


def limite_superior_binomial(k: int, n: int, alpha: float) -> float:
    """Límite superior Clopper-Pearson unilateral: P_p(X <= k) = alpha."""
    if type(k) is not int or type(n) is not int or n < 1 or not 0 <= k <= n or not 0 < alpha < 1:
        raise ValueError("Conteo o alpha inválido")
    if k == n:
        return 1.0
    if k == 0:
        return 1 - alpha ** (1 / n)

    def cdf_at(p):
        logpmf = (math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1)
                  + k * math.log(p) + (n - k) * math.log1p(-p))
        term = math.exp(logpmf)
        total = term
        for j in range(k, 0, -1):
            term *= (j / (n - j + 1)) * ((1 - p) / p)
            total += term
        return total

    lo = k / n
    hi = 1.0 - 1e-15
    for _ in range(60):
        mid = (lo + hi) / 2
        if cdf_at(mid) > alpha:
            lo = mid
        else:
            hi = mid
    return hi


def hash_archivo(path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def hash_plan(path) -> str:
    return hash_archivo(path)


def estimar_matrices(mask, y):
    """Media y sandwich del piloto; acepta arrays bool [B,F,Q,R]."""
    nobs = mask.sum(axis=(1, 2, 3))
    successes = (y & mask).sum(axis=(1, 2, 3))
    phat = np.divide(successes, nobs, out=np.full(nobs.shape, np.nan), where=nobs > 0)
    resid = (y.astype(float) - phat[:, None, None, None]) * mask
    family_sums = resid.sum(axis=(2, 3))
    reader_sums = resid.sum(axis=(1, 2))
    pair_sums = resid.sum(axis=2)
    nf = mask.any(axis=(2, 3)).sum(axis=1)
    nr = mask.any(axis=(1, 2)).sum(axis=1)
    npair = mask.any(axis=2).sum(axis=(1, 2))
    fam_part = (nf / (nf - 1)) * np.square(family_sums).sum(axis=1)
    read_part = (nr / (nr - 1)) * np.square(reader_sums).sum(axis=1)
    pair_part = (npair / (npair - 1)) * np.square(pair_sums).sum(axis=(1, 2))
    variance = (fam_part + read_part - pair_part) / np.square(nobs)
    valid = (nobs > 0) & (nf > 1) & (nr > 1) & (npair > 1) & (variance > 0) & np.isfinite(variance)
    se = np.sqrt(np.maximum(variance, 0))
    return phat, se, valid


def simular_lote(plan: ConfigPlan, p: float, rho_familia: float, rho_lector: float,
                 perdida: float, repeticiones: int, semilla: int):
    """Devuelve por réplica (p_hat, se, válida); memoria temporal <= lote×960."""
    plan.validar()
    if type(repeticiones) is not int or repeticiones < 1 or not 0 < p < 1:
        raise ValueError("p o número de réplicas inválidos")
    if min(rho_familia, rho_lector) < 0 or rho_familia + rho_lector > 1 or not 0 <= perdida < 1:
        raise ValueError("Parámetros DGP inválidos")
    rng = np.random.Generator(np.random.PCG64(semilla))
    out_p, out_se, out_valid = [], [], []
    normal = NormalDist()
    threshold = normal.inv_cdf(p)
    residual_scale = math.sqrt(1 - rho_familia - rho_lector)
    shape = (plan.familias, plan.cuestiones, plan.lectores)
    for start in range(0, repeticiones, plan.lote):
        b = min(plan.lote, repeticiones - start)
        f_effect = rng.standard_normal((b, plan.familias)) * math.sqrt(rho_familia)
        r_effect = rng.standard_normal((b, plan.lectores)) * math.sqrt(rho_lector)
        eps = rng.standard_normal((b,) + shape) * residual_scale
        latent = f_effect[:, :, None, None] + r_effect[:, None, None, :] + eps
        mask = rng.random((b,) + shape) >= perdida
        y = (latent < threshold) & mask
        phat, se, valid = estimar_matrices(mask, y)
        out_p.extend(phat.tolist())
        out_se.extend(se.tolist())
        out_valid.extend(valid.tolist())
    return np.asarray(out_p), np.asarray(out_se), np.asarray(out_valid, dtype=bool)


def critical_statistic(phat, se, boundary: float, side: str):
    if side == "lower":
        return (phat - boundary) / se
    if side == "upper":
        return (boundary - phat) / se
    raise ValueError("Cola inválida")


def quantile_report(values: Iterable[float], alpha: float = .05):
    a = np.asarray(list(values), dtype=float)
    if a.size == 0 or not np.all(np.isfinite(a)):
        raise ValueError("Valores vacíos o no finitos")
    return {
        "n": int(a.size), "media": float(a.mean()), "min": float(a.min()),
        "q025": float(np.quantile(a, .025)), "q975": float(np.quantile(a, .975)),
        "max": float(a.max()),
    }


def wilson(k: int, n: int, alpha: float = .05):
    if type(k) is not int or type(n) is not int or n < 1 or not 0 <= k <= n or not 0 < alpha < .5:
        raise ValueError("Conteo o nivel inválido")
    z = NormalDist().inv_cdf(1 - alpha / 2)
    p = k / n
    d = 1 + z * z / n
    center = (p + z * z / (2 * n)) / d
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [max(0.0, center - half), min(1.0, center + half)]


def frequency(k: int, n: int):
    return {"count": int(k), "denominator_valid": int(n), "rate": float(k / n) if n else None,
            "mcse": float(math.sqrt((k / n) * (1 - k / n) / n)) if n else None,
            "wilson95_mc_interval": wilson(k, n) if n else None}


def run_training(plan: ConfigPlan):
    plan.validar()
    normal = NormalDist()
    z90 = normal.inv_cdf(.95)
    stats = {}
    counts = []
    for si, (name, rf, rr, loss) in enumerate(plan.escenarios):
        for pi, (p, boundary, side) in enumerate(((.40, .40, "lower"), (.60, .60, "upper"))):
            seed = plan.semilla("training", si, pi)
            phat, se, valid = simular_lote(plan, p, rf, rr, loss, plan.entrenamiento_por_celda, seed)
            scores = critical_statistic(phat[valid], se[valid], boundary, side)
            stats[(name, f"{p:.2f}", side)] = scores
            rank = min(scores.size, int(math.ceil((1 - plan.tasa_objetivo_entrenamiento) * (scores.size + 1))))
            selected = float(np.partition(scores, rank - 1)[rank - 1])
            counts.append({"scenario": name, "p": p, "side": side, "seed": seed,
                           "valid": int(valid.sum()), "inconclusive": int((~valid).sum()),
                           "selected_rank_1_based": int(rank), "tail_critical_candidate": selected})
    c = umbral_comun(stats, plan.tasa_objetivo_entrenamiento)
    return {"plan_version": "p5-v1", "critical": c, "target_training_rate": plan.tasa_objetivo_entrenamiento,
            "training_cells": counts, "rule": "strict >; maximum empirical order statistic across 2 tails × scenarios",
            "original_z90": z90}


def validate_training(plan, training):
    """Validar el diseño, celdas, recuentos y máximo antes de leer las nuevas semillas."""
    cells = training.get("training_cells")
    if (training.get("plan_version") != "p5-v1" or type(cells) is not list or
            len(cells) != plan.celdas_limite_familiar or
            training.get("target_training_rate") != plan.tasa_objetivo_entrenamiento):
        raise ValueError("Artefacto de entrenamiento inválido")
    for i, row in enumerate(cells):
        si, pi = divmod(i, 2)
        n = row["valid"]
        if (row["scenario"] != plan.escenarios[si][0] or row["p"] != (.40, .60)[pi] or
                row["side"] != ("lower", "upper")[pi] or row["seed"] != plan.semilla("training", si, pi)
                or type(n) is not int or not (0 < n <= plan.entrenamiento_por_celda)
                or n + row["inconclusive"] != plan.entrenamiento_por_celda
                or row["selected_rank_1_based"] != min(n, math.ceil((1 - plan.tasa_objetivo_entrenamiento) * (n + 1)))
                or not math.isfinite(row["tail_critical_candidate"])):
            raise ValueError("Celda incompatible con el plan")
    selected = max(row["tail_critical_candidate"] for row in cells)
    if selected <= 0 or selected != training.get("critical"):
        raise ValueError("El crítico no coincide con el máximo fijado")


def run_validation(plan: ConfigPlan, training: dict):
    plan.validar()
    validate_training(plan, training)
    critical = float(training["critical"])
    z90, z95 = NormalDist().inv_cdf(.95), NormalDist().inv_cdf(.975)
    cells, checks = [], []
    per_cell_alpha = plan.alpha_familiar / plan.celdas_limite_familiar
    for si, (name, rf, rr, loss) in enumerate(plan.escenarios):
        for pi, p in enumerate((.40, .60, .50)):
            seed = plan.semilla("validation", si, pi)
            phat, se, valid = simular_lote(plan, p, rf, rr, loss, plan.validacion_por_celda, seed)
            pp, ss = phat[valid], se[valid]
            orig90 = (pp - z90 * ss <= p) & (p <= pp + z90 * ss)
            orig95 = (pp - z95 * ss <= p) & (p <= pp + z95 * ss)
            calibrated = (pp - critical * ss <= p) & (p <= pp + critical * ss)
            report = {"scenario": name, "p": p, "seed": seed, "valid": int(valid.sum()),
                      "inconclusive": int((~valid).sum()), "n_validation": plan.validacion_por_celda,
                      "original_z_ci90_inclusion": frequency(int(orig90.sum()), int(valid.sum())),
                      "original_z_ci95_inclusion": frequency(int(orig95.sum()), int(valid.sum())),
                      "calibrated_interval_inclusion_empirical_only": frequency(int(calibrated.sum()), int(valid.sum())),
                      "interval_denominator_rule": "valid repetitions only; inconclusives reported separately"}
            if p in (.40, .60):
                false_equiv = int(decision(pp, ss, plan.margen_inferior,
                                           plan.margen_superior, critical).sum())
                # Conservador ante inconclusas: añadirlas como fallos del control, no excluirlas.
                k_bound = false_equiv + int((~valid).sum())
                upper = limite_superior_binomial(k_bound, plan.validacion_por_celda, per_cell_alpha)
                original = int(decision(pp, ss, plan.margen_inferior, plan.margen_superior, z90).sum())
                report.update({"false_equivalence_acceptances": false_equiv,
                               "size_gate_failure_count": k_bound,
                               "calibrated_equivalence": frequency(false_equiv, plan.validacion_por_celda),
                               "original_z90_equivalence": frequency(original, plan.validacion_por_celda),
                               "cp_upper_one_sided_bonferroni": upper,
                               "cp_alpha_per_check": per_cell_alpha,
                               "pass_cell": upper <= plan.alpha})
                checks.append(bool(upper <= plan.alpha))
            else:
                accept = decision(pp, ss, plan.margen_inferior, plan.margen_superior, critical)
                original_accept = decision(pp, ss, plan.margen_inferior,
                                           plan.margen_superior, z90)
                report["calibrated_equivalence_pilot_power_reference"] = frequency(
                    int(accept.sum()), plan.validacion_por_celda)
                report["original_z90_equivalence_power_reference"] = frequency(
                    int(original_accept.sum()), plan.validacion_por_celda)
            cells.append(report)
    return {"plan_version": "p5-v1", "critical": critical, "validation_cells": cells,
            "simultaneous_size_gate": {"checks": plan.celdas_limite_familiar, "passed": all(checks),
                                       "rule": "one-sided exact CP upper bound at alpha_family/6 <= .05; inconclusives count as failures"}}


def verify_source(path, expected_sha256):
    if hash_archivo(path) != expected_sha256:
        raise ValueError("SHA-256 del simulador no coincide con el plan congelado")


def write_json(path, payload):
    with Path(path).open("x", encoding="utf-8", newline="\n") as f:
        json.dump(payload, f, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False)
        f.write("\n")


def load_plan(path):
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    if raw.get("protocol_id") != "p5-calibracion-tost-v1":
        raise ValueError("Identificador de protocolo desconocido")
    p = raw["config"]
    p["escenarios"] = tuple(tuple(row) for row in p["escenarios"])
    plan = ConfigPlan(**p).validar()
    return raw, plan


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("training", "validation"))
    parser.add_argument("--plan", required=True)
    parser.add_argument("--simulator", help="Ruta al simulador original cuyo SHA figura en el plan")
    parser.add_argument("--out", required=True)
    parser.add_argument("--training", help="Artefacto de entrenamiento congelado requerido para validation")
    parser.add_argument("--plan-sha256", required=True)
    parser.add_argument("--training-sha256")
    args = parser.parse_args(argv)
    if np is None:
        parser.error("Este experimento requiere NumPy 2.2.6")
    if hash_archivo(args.plan) != args.plan_sha256:
        parser.error("No coincide la huella externa del plan")
    if Path(args.out).exists():
        parser.error("La salida ya existe, elija otro destino para la réplica")
    raw, plan = load_plan(args.plan)
    runtime = raw.get("runtime", {})
    simulator = Path(args.simulator) if args.simulator else Path(__file__).with_name("simulador.py")
    verify_source(simulator, raw["simulator_sha256"])
    if runtime.get("numpy_version_required") != np.__version__:
        raise ValueError("Versión NumPy no coincide con plan")
    python_version = __import__("platform").python_version()
    if runtime.get("python_version_required") != python_version:
        raise ValueError("Versión Python no coincide con plan")
    plan_sha = hash_plan(args.plan)
    code_sha = hash_archivo(__file__)
    source_sha = hash_archivo(simulator)
    if raw.get("calibrator_sha256") != code_sha:
        raise ValueError("SHA-256 del calibrador no coincide con el plan congelado")
    if args.phase == "training":
        result = {"result": run_training(plan)}
    else:
        if not args.training or not args.training_sha256:
            parser.error("validation requiere --training y --training-sha256")
        if hash_archivo(args.training) != args.training_sha256:
            parser.error("Artefacto de entrenamiento alterado")
        training_raw = json.loads(Path(args.training).read_text(encoding="utf-8"))
        if (training_raw.get("plan_sha256") != plan_sha or training_raw.get("simulator_sha256") != source_sha
                or training_raw.get("code_sha256") != code_sha or training_raw.get("phase") != "training"):
            raise ValueError("Training no corresponde al mismo plan/simulador")
        result = run_validation(plan, training_raw["result"])
        result["training_sha256"] = args.training_sha256
    result.update({"protocol_id": raw["protocol_id"], "plan_sha256": plan_sha,
                   "code_sha256": code_sha, "simulator_sha256": source_sha,
                   "numpy_version": np.__version__, "python_version": python_version,
                   "phase": args.phase})
    write_json(args.out, result)


if __name__ == "__main__":
    main()
