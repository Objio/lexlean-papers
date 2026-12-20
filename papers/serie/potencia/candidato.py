"""Frozen, single-CLI prospective validation for the 80 x 2 x 64 design.

The script stores only aggregate counts; it never writes simulated cell data.
It reuses the existing calibration and budget modules by import.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import platform
from pathlib import Path
from statistics import NormalDist

from papers.serie.potencia import calibrar, presupuesto


ROOT = Path(__file__).resolve().parent
PLAN_PATH = ROOT / "plan_candidato.json"
PLAN_SHA256 = "9c7213579ba1fcd7ee3b00880cfa255c717a76a5a6e9f4232f6310ff3788174b"
CRITICAL = 1.9547584218976588
LOWER, UPPER = 0.40, 0.60
ALPHA_FAMILY = 0.05
EXACT_CHECKS = 9
ALPHA_CELL = ALPHA_FAMILY / EXACT_CHECKS
SCENARIO_IDS = ("base", "heterogeneo", "selectivo")
P_VALUES = (0.40, 0.60, 0.50)
SEEDS = {"0.40": 13050101, "0.60": 13050102, "0.50": 13050103}
PINNED_SOURCES = {
    "calibrar.py": "b85ec8d70c35ec13b9aacc9dd17c057c3408b5bec907b93606a7f1f89b096dd7",
    "presupuesto.py": "506146f5ab2f49ef9736e8c2747d4778ce99f20cab9fc3e768affab5696c7bfb",
}
REQUIRED_REPORTING = [
    "valid_and_inconclusive_counts", "equivalence_counts_and_rates",
    "exact_boundary_upper_bounds_and_center_power_lower_bounds",
    "mean_retained_and_missing_cells_and_rates",
    "mean_valid_retained_score_and_bias_from_p",
    "mean_estimated_se", "Monte_Carlo_standard_errors",
    "paired_heterogeneous_vs_selective_discordances_difference_and_MCSE_by_p",
]


def validate_plan(plan: dict) -> None:
    """Reject deviations from the frozen design and decision rule."""
    if set(plan) != {
        "protocol_id", "design", "replicates_per_p", "batch_size", "runtime", "probabilities",
        "seed_by_p", "paired_random_draws", "scenarios", "decision_rule",
        "required_reporting", "source_sha256",
    }:
        raise ValueError("plan has missing or unexpected fields")
    if plan["protocol_id"] != "p5-candidato-80x2x64-v1":
        raise ValueError("unknown protocol")
    if plan["design"] != {
        "families": 80, "questions_per_family": 2, "readers": 64,
        "fully_crossed": True, "planned_reads": 10240,
    }:
        raise ValueError("design differs from frozen candidate")
    if plan["replicates_per_p"] != 20000 or plan["batch_size"] != 32:
        raise ValueError("replicate count or batch size differs from frozen candidate")
    if plan["runtime"] != {"python_version_required": "3.13.11",
                            "numpy_version_required": "2.2.6"}:
        raise ValueError("runtime pins differ from frozen candidate")
    if plan["probabilities"] != list(P_VALUES) or plan["seed_by_p"] != SEEDS:
        raise ValueError("probabilities or reserved seeds differ from frozen candidate")
    if plan["paired_random_draws"] != {
        "scope": "within each p block, reuse standardized family, reader, cell residual, and uniform arrays across all three scenarios",
        "seed_generator": "NumPy PCG64", "persist_observations": False,
    }:
        raise ValueError("paired random draw contract differs")
    expected_scenarios = [
        {"id": "base", "rho_family": .1, "rho_reader": .1,
         "loss_mechanism": "MCAR", "loss_probability": .05},
        {"id": "heterogeneo", "rho_family": .1, "rho_reader": .2,
         "loss_mechanism": "MCAR", "loss_probability": .1},
        {"id": "selectivo", "rho_family": .1, "rho_reader": .2,
         "loss_mechanism": "family_effect_sign", "loss_if_family_negative": .02,
         "loss_otherwise": .18},
    ]
    if plan["scenarios"] != expected_scenarios:
        raise ValueError("scenario DGP differs from frozen protocol")
    rule = plan["decision_rule"]
    if rule != {
        "lower": .4, "upper": .6, "critical": CRITICAL,
        "strict_interval_inside_bounds": True, "alpha_family": .05,
        "exact_check_count": 9, "alpha_per_exact_check": ALPHA_CELL,
        "boundary_upper_limit_max": .05, "center_power_lower_min": .9,
        "accept_candidate_only_if_all_gates_pass": True,
        "inconclusive_boundary_counts_as_failure": True,
        "inconclusive_center_counts_as_power_failure": True,
        "recruitment_recommendation": "none",
    }:
        raise ValueError("decision thresholds differ from frozen protocol")
    hashes = plan["source_sha256"]
    if hashes != PINNED_SOURCES:
        raise ValueError("pinned source hashes differ")
    if plan["required_reporting"] != REQUIRED_REPORTING:
        raise ValueError("required report fields differ")


def load_plan(path: Path = PLAN_PATH) -> dict:
    text = Path(path).read_text(encoding="utf-8")
    normalized = text.replace("\r\n", "\n").encode("utf-8")
    if hashlib.sha256(normalized).hexdigest() != PLAN_SHA256:
        raise ValueError("candidate plan SHA-256 differs from the frozen file")
    plan = json.loads(text)
    validate_plan(plan)
    return plan


def source_digest(path: Path) -> str:
    return hashlib.sha256(path.read_text(encoding="utf-8").encode("utf-8")).hexdigest()


def verify_sources(plan: dict) -> dict[str, str]:
    paths = {
        "calibrar.py": Path(calibrar.__file__),
        "presupuesto.py": Path(presupuesto.__file__),
    }
    actual = {name: source_digest(path) for name, path in paths.items()}
    if actual != plan["source_sha256"]:
        raise ValueError("imported calibration or budget source hash differs from plan")
    return actual


def require_new_output(path: Path) -> Path:
    out = Path(path)
    if out.exists():
        raise FileExistsError("output exists; choose a new path")
    if not out.parent.is_dir():
        raise FileNotFoundError("output parent directory must already exist")
    return out


def lower_bound_binomial(successes: int, trials: int, alpha: float) -> float:
    """One-sided exact Clopper-Pearson lower bound, via complement identity."""
    if type(successes) is not int or type(trials) is not int or not 0 <= successes <= trials:
        raise ValueError("invalid binomial counts")
    if trials < 1 or not 0 < alpha < 1:
        raise ValueError("invalid binomial alpha or denominator")
    return 1.0 - calibrar.limite_superior_binomial(trials - successes, trials, alpha)


def _new_metrics():
    return {
        "valid": 0, "equivalent": 0, "retained_cells": 0,
        "retained_fraction_sum": 0.0, "retained_fraction_square_sum": 0.0,
        "valid_score_sum": 0.0, "valid_score_square_sum": 0.0, "valid_score_n": 0,
        "valid_se_sum": 0.0, "valid_se_square_sum": 0.0, "valid_se_n": 0,
    }


def _final_cell(metrics: dict, scenario: str, p: float, planned: int) -> dict:
    valid = metrics["valid"]
    inconclusive = planned - valid
    equivalent = metrics["equivalent"]
    rate = equivalent / planned
    cells_per_rep = 80 * 2 * 64
    retained_rate = metrics["retained_cells"] / (planned * cells_per_rep)
    missing_cells = planned * cells_per_rep - metrics["retained_cells"]
    retained_var = (max(0.0, (metrics["retained_fraction_square_sum"] -
                              metrics["retained_fraction_sum"] ** 2 / planned) / (planned - 1))
                    if planned > 1 else 0.0)
    score_n = metrics["valid_score_n"]
    if score_n > 1:
        score_var = max(0.0, (metrics["valid_score_square_sum"] -
                              metrics["valid_score_sum"] ** 2 / score_n) / (score_n - 1))
        score_mcse = math.sqrt(score_var / score_n)
    else:
        score_mcse = None
    se_n = metrics["valid_se_n"]
    if se_n > 1:
        se_var = max(0.0, (metrics["valid_se_square_sum"] -
                           metrics["valid_se_sum"] ** 2 / se_n) / (se_n - 1))
        se_mcse = math.sqrt(se_var / se_n)
    else:
        se_mcse = None
    row = {
        "scenario": scenario, "p": p, "planned": planned,
        "valid": valid, "inconclusive": inconclusive,
        "equivalent_count": equivalent, "equivalence_rate": rate,
        "equivalence_mcse": math.sqrt(rate * (1 - rate) / planned),
        "mean_retained_cells": metrics["retained_cells"] / planned,
        "mean_missing_cells": missing_cells / planned,
        "mean_retained_rate": retained_rate,
        "mean_missing_rate": missing_cells / (planned * cells_per_rep),
        "mean_retained_rate_mcse": math.sqrt(retained_var / planned) if planned > 1 else None,
        "mean_missing_rate_mcse": math.sqrt(retained_var / planned) if planned > 1 else None,
        "mean_valid_retained_score": (metrics["valid_score_sum"] / metrics["valid_score_n"]
                                       if metrics["valid_score_n"] else None),
        "mean_valid_retained_score_mcse": score_mcse,
        "mean_estimated_se": metrics["valid_se_sum"] / se_n if se_n else None,
        "mean_estimated_se_mcse": se_mcse,
    }
    mean_score = row["mean_valid_retained_score"]
    row["bias_from_p"] = mean_score - p if mean_score is not None else None
    row["bias_from_p_mcse"] = score_mcse
    if p in (LOWER, UPPER):
        # Treat every inconclusive replicate as a failure of the size gate.
        failures = equivalent + inconclusive
        bound = calibrar.limite_superior_binomial(failures, planned, ALPHA_CELL)
        row.update({"boundary_failure_count": failures,
                    "exact_cp_upper_simultaneous": bound,
                    "gate_pass": bound <= .05})
    else:
        lower = lower_bound_binomial(equivalent, planned, ALPHA_CELL)
        row.update({"center_power_success_count": equivalent,
                    "exact_cp_lower_simultaneous": lower,
                    "gate_pass": lower >= .90})
    return row


def simulate_block(plan: dict, p: float, *, repetitions: int, seed: int) -> dict:
    """Run one p block, pairing primitive draws across scenarios in RAM only."""
    validate_plan(plan)
    if calibrar.np is None:
        raise RuntimeError("NumPy is required for the simulation block")
    if p not in P_VALUES or type(repetitions) is not int or repetitions < 2:
        raise ValueError("invalid p or repetitions")
    if type(seed) is not int or seed < 0:
        raise ValueError("invalid PCG64 seed")
    np = calibrar.np
    rng = np.random.Generator(np.random.PCG64(seed))
    normal = NormalDist()
    threshold = normal.inv_cdf(p)
    n_families, n_questions, n_readers = 80, 2, 64
    rho_family = .1
    scenario_metrics = {name: _new_metrics() for name in SCENARIO_IDS}
    paired = {"heterogeneo_only": 0, "selectivo_only": 0,
              "difference_sum": 0, "difference_square_sum": 0}

    for start in range(0, repetitions, 32):
        batch = min(32, repetitions - start)
        z_family = rng.standard_normal((batch, n_families))
        z_reader = rng.standard_normal((batch, n_readers))
        z_residual = rng.standard_normal((batch, n_families, n_questions, n_readers))
        u_loss = rng.random((batch, n_families, n_questions, n_readers))
        family_effect = z_family * math.sqrt(rho_family)
        family_broadcast = family_effect[:, :, None, None]
        decisions = {}

        for scenario in plan["scenarios"]:
            rho_reader = scenario["rho_reader"]
            residual_scale = math.sqrt(1 - rho_family - rho_reader)
            latent = (family_broadcast + z_reader[:, None, None, :] * math.sqrt(rho_reader)
                      + z_residual * residual_scale)
            if scenario["id"] == "selectivo":
                loss_probability = np.where(family_effect < 0,
                                            scenario["loss_if_family_negative"],
                                            scenario["loss_otherwise"])
                loss_probability = loss_probability[:, :, None, None]
            else:
                loss_probability = scenario["loss_probability"]
            mask = u_loss >= loss_probability
            observed = (latent < threshold) & mask
            with np.errstate(divide="ignore", invalid="ignore"):
                mean, se, valid = calibrar.estimar_matrices(mask, observed)
            accepted = np.zeros(batch, dtype=bool)
            if valid.any():
                accepted[valid] = calibrar.decision(
                    mean[valid], se[valid], LOWER, UPPER, CRITICAL)
            state = scenario_metrics[scenario["id"]]
            state["valid"] += int(valid.sum())
            state["equivalent"] += int(accepted.sum())
            retained_per_rep = mask.sum(axis=(1, 2, 3)).astype(np.float64)
            retained_fraction = retained_per_rep / (n_families * n_questions * n_readers)
            state["retained_cells"] += int(retained_per_rep.sum())
            state["retained_fraction_sum"] += float(retained_fraction.sum())
            state["retained_fraction_square_sum"] += float(np.square(retained_fraction).sum())
            if valid.any():
                state["valid_score_sum"] += float(mean[valid].sum())
                state["valid_score_square_sum"] += float(np.square(mean[valid]).sum())
                state["valid_score_n"] += int(valid.sum())
                state["valid_se_sum"] += float(se[valid].sum())
                state["valid_se_square_sum"] += float(np.square(se[valid]).sum())
                state["valid_se_n"] += int(valid.sum())
            decisions[scenario["id"]] = accepted

        difference = decisions["selectivo"].astype(np.int8) - decisions["heterogeneo"].astype(np.int8)
        paired["heterogeneo_only"] += int(np.count_nonzero(difference == -1))
        paired["selectivo_only"] += int(np.count_nonzero(difference == 1))
        paired["difference_sum"] += int(difference.sum())
        paired["difference_square_sum"] += int(np.square(difference.astype(np.int16)).sum())

    cells = [_final_cell(scenario_metrics[name], name, p, repetitions)
             for name in SCENARIO_IDS]
    mean_difference = paired["difference_sum"] / repetitions
    if repetitions > 1:
        sample_variance = max(0.0, (paired["difference_square_sum"] -
                                    paired["difference_sum"] ** 2 / repetitions) / (repetitions - 1))
        paired_mcse = math.sqrt(sample_variance / repetitions)
    else:
        paired_mcse = None
    return {
        "p": p, "seed": seed, "planned": repetitions, "cells": cells,
        "paired": {
            "comparison": "heterogeneo_vs_selectivo",
            "n_planned": repetitions,
            "heterogeneo_only": paired["heterogeneo_only"],
            "selectivo_only": paired["selectivo_only"],
            "discordant_total": paired["heterogeneo_only"] + paired["selectivo_only"],
            "difference_rate_selectivo_minus_heterogeneo": mean_difference,
            "difference_mcse": paired_mcse,
        },
    }


def run_study(plan: dict) -> dict:
    """Execute only the three frozen study blocks; never used by unit tests."""
    validate_plan(plan)
    if calibrar.np is None:
        raise RuntimeError("NumPy is required for the candidate study")
    runtime = plan["runtime"]
    if (platform.python_version() != runtime["python_version_required"] or
            calibrar.np.__version__ != runtime["numpy_version_required"]):
        raise RuntimeError("Python or NumPy version differs from the frozen runtime")
    source_hashes = verify_sources(plan)
    blocks = []
    for p in P_VALUES:
        blocks.append(simulate_block(plan, p, repetitions=20000,
                                     seed=SEEDS[f"{p:.2f}"]))
    all_cells = [cell for block in blocks for cell in block["cells"]]
    boundary = [row for row in all_cells if row["p"] in (LOWER, UPPER)]
    center = [row for row in all_cells if row["p"] == .50]
    return {
        "protocol_id": plan["protocol_id"],
        "plan_sha256": PLAN_SHA256,
        "candidate_code_sha256": source_digest(Path(__file__)),
        "source_sha256": source_hashes,
        "python_version": platform.python_version(),
        "numpy_version": calibrar.np.__version__,
        "mode": "fixed_candidate_validation",
        "human_subjects": False,
        "observations_persisted": False,
        "blocks": blocks,
        "acceptance_gate": {
            "boundary_checks": len(boundary),
            "center_checks": len(center),
            "all_boundary_upper_bounds_le_0_05": all(row["gate_pass"] for row in boundary),
            "all_center_power_lower_bounds_ge_0_90": all(row["gate_pass"] for row in center),
            "candidate_gate_passes": (len(boundary) == 6 and len(center) == 3 and
                                      all(row["gate_pass"] for row in boundary + center)),
            "recruitment_recommendation": "none",
        },
    }


def write_new_json(path: Path, report: dict) -> None:
    with Path(path).open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(report, stream, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False)
        stream.write("\n")


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True,
                        help="new aggregate JSON output path; existing files are never overwritten")
    args = parser.parse_args(argv)
    try:
        out = require_new_output(args.out)
        plan = load_plan()
        report = run_study(plan)
        write_new_json(out, report)
    except (ValueError, FileExistsError, RuntimeError, OSError) as exc:
        parser.error(str(exc))
    print(json.dumps({
        "protocol_id": report["protocol_id"],
        "candidate_gate_passes": report["acceptance_gate"]["candidate_gate_passes"],
        "out": str(out), "sha256": presupuesto.digest(out),
    }, sort_keys=True))


if __name__ == "__main__":
    main()
