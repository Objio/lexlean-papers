import json
import unittest

from corpus_and_oracle import self_test as oracle_self_test
from oracle_cli import check_superscript_collision, search_norm_segment, verify_case
from stress_856_real_gaceta import run_benchmark


class TestLexLeanEmp001(unittest.TestCase):
    def test_corpus_and_oracle_self_test(self) -> None:
        oracle_self_test()

    def test_search_art_114_returns_p55_not_p25(self) -> None:
        res = search_norm_segment("Artículo 114 G.O. 11257", edition="11257", role="cuerpo", exact_article=114, top_k=1)
        self.assertEqual(res["hits"][0]["id"], "11257:art:114")
        self.assertEqual(res["hits"][0]["page_pdf"], 55)
        self.assertEqual(res["hits"][0]["printed_folio"], "41")

    def test_search_footnote_disjoint(self) -> None:
        res = search_norm_segment("Texto original artículo 11", edition="11257", role="nota_pie", exact_article=None, top_k=3)
        self.assertGreaterEqual(len(res["hits"]), 1)
        self.assertTrue(all(h["role"] == "nota_pie" for h in res["hits"]))

    def test_collision_guard_all_4_pairs(self) -> None:
        for num in (8, 9, 10, 11, 81, 92, 103, 114):
            self.assertTrue(check_superscript_collision(num)["collision_detected"], f"missing {num}")
        self.assertFalse(check_superscript_collision(200)["collision_detected"])

    def test_verify_case_deterministic(self) -> None:
        c1 = verify_case(json.dumps({"tipo": "deuda_civil_general", "acto_alguacil": True, "validez_cpc61": False}))
        self.assertEqual(c1["verdict"], "NO_INTERRUMPE_DEUDA_VIVA")
        self.assertEqual(c1["failed_premise"], "validez_cpc61")
        self.assertEqual(c1["sorry_count"], 0)
        c5_pre = verify_case(json.dumps({"tipo": "vacatio_legis_art11_74_25", "fecha_hecho": "2026-09-15"}))
        c5_post = verify_case(json.dumps({"tipo": "vacatio_legis_art11_74_25", "fecha_hecho": "2026-11-05"}))
        self.assertEqual(c5_pre["verdict"], "NO_VIGENTE_AUN_VACATIO_LEGIS")
        self.assertEqual(c5_post["verdict"], "VIGENTE")

    def test_stress_856_reproducible(self) -> None:
        res = run_benchmark()
        self.assertEqual(res["corpus_total_segments"], 856)
        self.assertEqual(len(res["real_numeric_collisions_found"]), 4)
        self.assertEqual(res["combined_queries"]["arm_a_flat_ocr"]["recall_at_1"], 3.1)
        self.assertEqual(res["combined_queries"]["arm_b_normsegment_v1"]["recall_at_1"], 100.0)
        self.assertEqual(res["combined_queries"]["arm_a_flat_ocr"]["mrr"], 0.073)
        self.assertEqual(res["combined_queries"]["arm_b_normsegment_v1"]["mrr"], 1.0)


if __name__ == "__main__":
    unittest.main()
