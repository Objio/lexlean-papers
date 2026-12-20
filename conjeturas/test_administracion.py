import json
from pathlib import Path
import unittest

from administracion import delegacion, report, temporal


class ReproduccionNumerica(unittest.TestCase):
    def test_saved_result_matches_regeneration(self):
        saved = json.loads((Path(__file__).resolve().parents[1]/"evidencia/administracion.json").read_text(encoding="utf-8"))
        self.assertEqual(saved, report())

    def test_delegacion_counts_and_tristate_cases(self):
        r = delegacion()
        self.assertEqual(r["profiles"], 1024)
        self.assertEqual(r["competence_profiles"], 768)
        self.assertEqual((r["avocation"], r["substitution_trigger"], r["both"], r["union"]),
                         (32, 448, 14, 466))
        self.assertEqual(r["difference_from_avocation_only"], 434)
        self.assertEqual((r["complete_predicates"], r["complete_mismatches"]), (4096, 0))
        self.assertEqual((r["one_unknown_profiles"], r["one_unknown_mismatches"]), (4096, 0))
        self.assertEqual((r["no_trigger_profiles"], r["no_trigger_differences"]), (96, 0))
        self.assertEqual((r["no_notice_profiles"], r["no_notice_avocation"], r["no_notice_substitution"]),
                         (384, 0, 224))

    def test_temporal_counts_and_boundary_controls(self):
        r = temporal()
        self.assertEqual(r["profiles"], 648)
        self.assertEqual(r["oracle_mismatches"], 0)
        self.assertEqual((r["outside_or_unknown_profiles"], r["outside_or_unknown_leaks"]), (486, 0))
        self.assertEqual((r["vacatio_profiles"], r["vacatio_differences"]), (6, 4))
        self.assertEqual((r["post_profiles"], r["post_differences"]), (6, 4))
        self.assertEqual((r["new_route_profiles"], r["other_gate_false"]), (15, 5))
        self.assertEqual((r["pending_post_profiles"], r["pending_post_support"]), (9, 0))
        self.assertEqual((r["pre_unresolved_profiles"], r["pre_unresolved_abstentions"]), (36, 24))


if __name__ == "__main__":
    unittest.main()
