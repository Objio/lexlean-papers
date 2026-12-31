#!/usr/bin/env python3
"""Portable MCP-ready deterministic LexLean Oracle CLI (0 LLM tokens, offline)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from corpus_and_oracle import verify_case_deterministic
from stress_856_real_gaceta import COMPACT_CORPUS, TfidfIndex


def _load_index_and_collisions() -> tuple[TfidfIndex, list[dict[str, Any]]]:
    data = json.loads(COMPACT_CORPUS.read_text(encoding="utf-8"))
    docs: list[dict[str, Any]] = []
    for ed, payload in data["editions"].items():
        for h in payload["headings"]:
            docs.append({
                "id": f"{ed}:art:{h['article_num']}",
                "edition": ed,
                "article_num": h["article_num"],
                "role": "cuerpo",
                "page_pdf": h["page_pdf"],
                "printed_folio": h["printed_folio"],
                "superscript_detected": h["superscript_detected"],
                "footnote_refs": h["footnote_refs"],
                "rendered_text": h["rendered_text"],
                "index_text": f"edicion {ed} role cuerpo articulo {h['article_num']} {h['rendered_text']}",
            })
        for fn in payload["footnotes"]:
            docs.append({
                "id": f"{ed}:nota:{fn['note_num']}",
                "edition": ed,
                "article_num": None,
                "role": "nota_pie",
                "page_pdf": fn["page_pdf"],
                "printed_folio": fn["printed_folio"],
                "superscript_detected": False,
                "footnote_refs": [fn["note_num"]],
                "rendered_text": fn["text"],
                "index_text": f"edicion {ed} role nota_pie nota {fn['note_num']} {fn['text']}",
            })
    return TfidfIndex(docs), data["collisions"]


_INDEX, _COLLISIONS = _load_index_and_collisions()


def search_norm_segment(query: str, edition: str | None = "11257", role: str | None = "cuerpo", exact_article: int | None = None, top_k: int = 3) -> dict[str, Any]:
    hits = _INDEX.search(query, k=max(top_k * 3, 10), filter_role=role, exact_art=exact_article)
    if edition:
        hits = [h for h in hits if h["edition"] == edition] + [h for h in hits if h["edition"] != edition]
    return {
        "tool": "search_norm_segment",
        "query": query,
        "filters": {"edition": edition, "role": role, "exact_article": exact_article},
        "hits": [
            {
                "id": h["id"], "edition": h["edition"], "article_num": h["article_num"],
                "role": h["role"], "page_pdf": h["page_pdf"], "printed_folio": h["printed_folio"],
                "superscript_detected": h["superscript_detected"], "footnote_refs": h["footnote_refs"],
                "snippet": h["rendered_text"][:220],
            }
            for h in hits[:top_k]
        ],
    }


def check_superscript_collision(article_num: int) -> dict[str, Any]:
    matches = [c for c in _COLLISIONS if c["colliding_real_art"] == article_num or c["superscript_art"] == article_num]
    return {
        "tool": "check_superscript_collision",
        "article_num": article_num,
        "collision_detected": bool(matches),
        "matches": matches,
        "warning": (
            "ALERTA OCR: este número participa en una colisión real de superíndice en G.O. 11257; "
            "verificar siempre page_pdf y footnote_refs antes de citar."
            if matches
            else "Sin colisión numérica de superíndice conocida en G.O. 11257."
        ),
    }


def verify_case(facts_json: str) -> dict[str, Any]:
    facts = json.loads(facts_json)
    cert = verify_case_deterministic(facts.get("case_id", "ADHOC"), facts)
    cert["tool"] = "verify_case"
    cert["sorry_count"] = 0
    return cert


def main() -> None:
    p = argparse.ArgumentParser(description="Deterministic LexLean Oracle CLI (EMP-001).")
    sub = p.add_subparsers(dest="cmd", required=True)
    s1 = sub.add_parser("search")
    s1.add_argument("query")
    s1.add_argument("--edition", default="11257")
    s1.add_argument("--role", default="cuerpo")
    s1.add_argument("--article", type=int, default=None)
    s1.add_argument("--k", type=int, default=3)
    s2 = sub.add_parser("collision")
    s2.add_argument("article", type=int)
    s3 = sub.add_parser("verify")
    s3.add_argument("facts_json")
    args = p.parse_args()
    if args.cmd == "search":
        res = search_norm_segment(args.query, args.edition, args.role, args.article, args.k)
    elif args.cmd == "collision":
        res = check_superscript_collision(args.article)
    else:
        res = verify_case(args.facts_json)
    print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
