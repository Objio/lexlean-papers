import unittest
from pathlib import Path

from papers.serie.potencia import calibrar, presupuesto
from papers.serie.potencia import candidato


class PlanTests(unittest.TestCase):
    def test_fixed_plan_has_exact_design_scenarios_and_seed_map(self):
        plan = candidato.load_plan()
        candidato.validate_plan(plan)
        self.assertEqual((plan["design"]["families"], plan["design"]["questions_per_family"],
                          plan["design"]["readers"], plan["design"]["planned_reads"]),
                         (80, 2, 64, 10240))
        self.assertTrue(plan["design"]["fully_crossed"])
        self.assertEqual(plan["replicates_per_p"], 20_000)
        self.assertEqual(plan["batch_size"], 32)
        self.assertEqual(plan["seed_by_p"], {"0.40": 13050101, "0.60": 13050102, "0.50": 13050103})
        self.assertEqual([s["id"] for s in plan["scenarios"]],
                         ["base", "heterogeneo", "selectivo"])
        self.assertEqual(plan["decision_rule"]["critical"], 1.9547584218976588)
        self.assertEqual(plan["decision_rule"]["alpha_per_exact_check"], 0.05 / 9)

    def test_plan_rejects_seed_reuse_scenario_drift_and_bad_budget(self):
        plan = candidato.load_plan()
        bad = dict(plan)
        bad["seed_by_p"] = dict(plan["seed_by_p"], **{"0.40": 13050102})
        with self.assertRaises(ValueError):
            candidato.validate_plan(bad)
        bad = dict(plan)
        bad["design"] = dict(plan["design"], readers=24)
        with self.assertRaises(ValueError):
            candidato.validate_plan(bad)
        bad = dict(plan)
        bad["scenarios"] = [dict(s) for s in plan["scenarios"]]
        bad["scenarios"][2]["loss_if_family_negative"] = 0.03
        with self.assertRaises(ValueError):
            candidato.validate_plan(bad)

    def test_reuses_pinned_engines_and_exact_bounds(self):
        self.assertIs(candidato.calibrar, calibrar)
        self.assertIs(candidato.presupuesto, presupuesto)
        self.assertEqual(candidato.verify_sources(candidato.load_plan()),
                         candidato.load_plan()["source_sha256"])
        self.assertAlmostEqual(candidato.lower_bound_binomial(10, 10, 0.05),
                               0.05 ** 0.1, places=12)
        self.assertAlmostEqual(candidato.lower_bound_binomial(0, 10, 0.05), 0.0)

    def test_existing_output_is_rejected_before_run(self):
        with self.assertRaises(FileExistsError):
            candidato.require_new_output(Path(candidato.PLAN_PATH))


@unittest.skipIf(calibrar.np is None, "NumPy is needed only for the local paired smoke test")
class PairedSmokeTests(unittest.TestCase):
    def test_development_block_is_deterministic_and_paired(self):
        plan = candidato.load_plan()
        a = candidato.simulate_block(plan, 0.50, repetitions=65, seed=63002)
        b = candidato.simulate_block(plan, 0.50, repetitions=65, seed=63002)
        self.assertEqual(a, b)
        self.assertEqual({row["scenario"] for row in a["cells"]},
                         {"base", "heterogeneo", "selectivo"})
        self.assertEqual(a["paired"]["n_planned"], 65)
        self.assertEqual(
            a["paired"]["difference_rate_selectivo_minus_heterogeneo"] * 65,
            a["paired"]["selectivo_only"] - a["paired"]["heterogeneo_only"],
        )
        for row in a["cells"]:
            self.assertEqual(row["planned"], 65)
            self.assertEqual(row["valid"] + row["inconclusive"], 65)
            self.assertTrue(0 <= row["mean_retained_rate"] <= 1)
            self.assertAlmostEqual(row["mean_retained_rate"] + row["mean_missing_rate"], 1.0)
            self.assertTrue(0 <= row["equivalence_rate"] <= 1)
            self.assertGreaterEqual(row["mean_retained_rate_mcse"], 0)


if __name__ == "__main__":
    unittest.main()
