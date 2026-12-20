import unittest
import importlib.util

NUMPY = importlib.util.find_spec("numpy") is not None
needs_numpy = unittest.skipUnless(NUMPY, "La simulación vectorial requiere NumPy 2.2.6")

from papers.serie.potencia.calibrar import (
    ConfigPlan,
    decision,
    estimar_matrices,
    hash_archivo,
    load_plan,
    limite_superior_binomial,
    simular_lote,
    umbral_comun,
)


class CalibrationTests(unittest.TestCase):
    @needs_numpy
    def test_shared_threshold_is_max_of_per_cell_higher_quantiles(self):
        stats = {
            ("base", ".40", "lower"): [1.0, 2.0, 3.0, 4.0],
            ("base", ".60", "upper"): [2.0, 4.0, 6.0, 8.0],
            ("reader_high", ".40", "lower"): [0.0, 5.0, 7.0, 9.0],
        }
        got = umbral_comun(stats, target_rate=0.25)
        self.assertEqual(got, 9.0)

    @needs_numpy
    def test_equivalence_uses_strict_common_threshold(self):
        self.assertTrue(decision(.5, .0625, .4, .6, 1.5))
        self.assertFalse(decision(.5, .0625, .4, .6, 1.6))
        self.assertFalse(decision(.4, 0.0, .4, .6, 0.0))

    def test_exact_one_sided_binomial_upper_bound(self):
        # 0/20: solve (1-u)^20 = .05; 20/20 must approach 1.
        self.assertAlmostEqual(limite_superior_binomial(0, 20, .05), 1 - .05 ** (1 / 20), places=10)
        self.assertGreater(limite_superior_binomial(20, 20, .05), .99)
        self.assertLess(limite_superior_binomial(0, 20000, .05 / 6), .001)

    def test_plan_contract_and_validation_cell_count(self):
        plan = ConfigPlan()
        plan.validar()
        self.assertEqual(plan.entrenamiento_por_celda, 10000)
        self.assertEqual(plan.validacion_por_celda, 20000)
        self.assertEqual(plan.celdas_limite_familiar, 6)
        self.assertEqual(plan.alpha_familiar / plan.celdas_limite_familiar, .05 / 6)

    @needs_numpy
    def test_bounded_numpy_smoke_is_reproducible(self):
        plan = ConfigPlan(lote=4)
        first = simular_lote(plan, .5, .1, .1, .05, 7, 9981)
        second = simular_lote(plan, .5, .1, .1, .05, 7, 9981)
        for left, right in zip(first, second):
            self.assertEqual(left.tolist(), right.tolist())
        self.assertEqual(first[0].shape, (7,))
        self.assertTrue(first[2].all())

    @needs_numpy
    def test_vectorized_estimator_matches_scalar_inclusion_exclusion(self):
        import math
        import numpy as np
        mask = np.ones((1, 3, 2, 3), dtype=bool)
        y = np.asarray([[[[1, 1, 1], [0, 0, 0]],
                         [[0, 0, 0], [1, 1, 1]],
                         [[1, 1, 1], [1, 1, 1]]]], dtype=bool)
        phat, se, valid = estimar_matrices(mask, y)
        n = int(mask.sum())
        p = float(y.sum() / n)
        sums_f, sums_r, sums_fr = {}, {}, {}
        for f in range(3):
            for q in range(2):
                for r in range(3):
                    e = int(y[0, f, q, r]) - p
                    sums_f[f] = sums_f.get(f, 0.0) + e
                    sums_r[r] = sums_r.get(r, 0.0) + e
                    sums_fr[(f, r)] = sums_fr.get((f, r), 0.0) + e
        parts_f = 3 / 2 * sum(v * v for v in sums_f.values())
        parts_r = 3 / 2 * sum(v * v for v in sums_r.values())
        parts_fr = 9 / 8 * sum(v * v for v in sums_fr.values())
        expected_se = math.sqrt((parts_f + parts_r - parts_fr) / n**2)
        self.assertTrue(valid[0])
        self.assertAlmostEqual(phat[0], p)
        self.assertAlmostEqual(se[0], expected_se)

    @needs_numpy
    def test_absent_responses_never_contribute_successes(self):
        import numpy as np
        mask = np.ones((1, 4, 2, 4), dtype=bool)
        y = np.ones(mask.shape, dtype=bool)
        mask[0, 0, 0, :] = False
        y[0, 2, 1, :] = False
        p, _, _ = estimar_matrices(mask, y)
        self.assertAlmostEqual(p[0], 24/28)
        self.assertFalse(decision(.50, 0., .4, .6, 1.96))

    def test_phases_cannot_share_a_seed(self):
        from dataclasses import replace
        default = ConfigPlan()
        with self.assertRaises(ValueError):
            replace(default, semilla_validacion_base=default.semilla_entrenamiento_base + 10).validar()

    def test_tampered_training_cannot_select_critical(self):
        from papers.serie.potencia.calibrar import validate_training
        base = ConfigPlan()
        with self.assertRaises(ValueError):
            validate_training(base, {"plan_version":"p5-v1","critical":1.0,"training_cells":[]})

    def test_plan_locks_source_and_calibrator_bytes(self):
        from pathlib import Path
        plan_path = Path(__file__).parent / "papers" / "serie" / "potencia" / "plan_calibracion_p5_v1.json"
        raw, plan = load_plan(plan_path)
        calibrator_path = Path(__file__).parent / "papers" / "serie" / "potencia" / "calibrar.py"
        self.assertEqual(raw["calibrator_sha256"], hash_archivo(calibrator_path))
        self.assertEqual(raw["test_sha256"], hash_archivo(__file__))
        self.assertEqual(raw["runtime"]["python_version_required"], "3.13.11")
        self.assertEqual(plan.validacion_por_celda, 20000)


if __name__ == "__main__":
    unittest.main()
