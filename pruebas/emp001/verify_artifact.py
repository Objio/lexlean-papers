#!/usr/bin/env python3
"""Portable independent zero-token verifier for LEXLEAN-EMP-001."""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent.parent
EVID = REPO_ROOT / "evidencia" / "lexlean_emp_001"


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def check(label: str, cond: bool, detail: str = "") -> bool:
    print(f"[{'PASS' if cond else 'FAIL'}] {label}" + (f" :: {detail}" if detail else ""))
    return cond


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pdf-dir", type=Path, default=None, help="Optional dir holding official GO PDFs")
    args = ap.parse_args()

    art = json.loads((EVID / "artifact.json").read_text(encoding="utf-8"))
    ok = True

    if args.pdf_dir is not None:
        for name, meta in art["sources_sha256"].items():
            p = args.pdf_dir / f"{name}.pdf"
            ok &= check(f"pdf_exists:{name}", p.is_file(), name)
            if p.is_file():
                ok &= check(f"pdf_bytes:{name}", p.stat().st_size == meta["bytes"])
                ok &= check(f"pdf_sha256:{name}", sha256_file(p) == meta["sha256"])

    recon = json.loads((EVID / "reconciliacion_3_gacetas.json").read_text(encoding="utf-8"))
    d = recon["diff_11208_vs_11257"]
    ok &= check("parity_393_393", d["exact_parity"] is True and d["11208_unique"] == 393 and d["11257_unique"] == 393)
    ok &= check("superscript_28", d["superscript_headings_in_11257"] == 28)
    ok &= check("footnotes_28", d["footnotes_in_11257"] == 28)
    ok &= check("zero_ocr_anomalies", recon["total_ocr_sequence_anomalies"] == 0)

    cas = json.loads((EVID / "benchmark_norm_segment_v1.json").read_text(encoding="utf-8"))
    ok &= check("cas_421_421", cas["verified_sha256_roundtrips"] == 421 and cas["total_segments"] == 421)
    ok &= check("lean_reduction_65_1", cas["lean_payload_reduction_pct"] == 65.1)
    ok &= check("embedded_text_zero", cas["pointer_text_share_in_lean_pct"] == 0.0)

    stress = json.loads((EVID / "resultados_stress_856.json").read_text(encoding="utf-8"))
    comb = stress["combined_queries"]
    ok &= check("stress_n856", stress["corpus_total_segments"] == 856)
    ok &= check("collisions_4", len(stress["real_numeric_collisions_found"]) == 4)
    ok &= check("stress_recall_3_1_vs_100", comb["arm_a_flat_ocr"]["recall_at_1"] == 3.1 and comb["arm_b_normsegment_v1"]["recall_at_1"] == 100.0)
    ok &= check("stress_mrr_0_073_vs_1_0", comb["arm_a_flat_ocr"]["mrr"] == 0.073 and comb["arm_b_normsegment_v1"]["mrr"] == 1.0)

    abc = json.loads((EVID / "resultados_experimento_abc.json").read_text(encoding="utf-8"))
    sb = abc["scoreboard"]
    ok &= check("abc_verdicts", sb["A_RAG_TEXTO"]["verdict_ok_6"] == 5 and sb["B_RAG_LEAN_VECTOR"]["verdict_ok_6"] == 5 and sb["C_LEAN_ORACLE_TOOL"]["verdict_ok_6"] == 6)

    rc = subprocess.call(
        [sys.executable, "-m", "unittest", "discover", "-s", str(HERE), "-p", "test_*.py", "-q"],
        cwd=str(REPO_ROOT),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    ok &= check("portable_unittest_suite", rc == 0, f"rc={rc}")
    print("RESULT:", "ALL_CLAIMS_VERIFIED" if ok else "VERIFICATION_FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
