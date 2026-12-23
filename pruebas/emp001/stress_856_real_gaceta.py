#!/usr/bin/env python3
"""Portable 0-token deterministic stress benchmark on 856 real RD Gaceta segments."""

from __future__ import annotations

import json
import math
import re
from collections import Counter
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent.parent
COMPACT_CORPUS = REPO_ROOT / "evidencia" / "lexlean_emp_001" / "corpus_856_gacetas_compact.json"

_TOK_RE = re.compile(r"[a-z0-9áéíóúñ]+", re.IGNORECASE)
_STOP = {
    "de", "la", "el", "en", "y", "a", "los", "las", "del", "que", "un", "una",
    "por", "para", "con", "es", "si", "se", "al", "su", "o", "no", "art",
    "articulo", "ley", "codigo", "penal", "republica", "dominicana", "go",
    "11257", "cual", "sobre", "trata", "dice",
}


def tok(s: str) -> list[str]:
    norm = (
        s.lower()
        .replace("á", "a").replace("é", "e").replace("í", "i")
        .replace("ó", "o").replace("ú", "u").replace("ñ", "n")
        .replace("⁴", "4").replace("³", "3").replace("²", "2").replace("¹", "1")
    )
    return [t for t in _TOK_RE.findall(norm) if t not in _STOP and len(t) >= 1]


class TfidfIndex:
    def __init__(self, docs: list[dict[str, Any]]) -> None:
        self.docs = docs
        self.doc_toks = [tok(d["index_text"]) for d in docs]
        self.df: Counter[str] = Counter()
        for ts in self.doc_toks:
            for t in set(ts):
                self.df[t] += 1
        self.n = len(docs)
        self.vecs = [self._vec(ts) for ts in self.doc_toks]
        self.norms = [math.sqrt(sum(v * v for v in vec.values())) or 1.0 for vec in self.vecs]

    def _vec(self, ts: list[str]) -> dict[str, float]:
        tf = Counter(ts)
        return {
            t: (c / max(1, len(ts))) * (math.log((self.n + 1) / (self.df.get(t, 0) + 1)) + 1.0)
            for t, c in tf.items()
        }

    def search(
        self,
        query: str,
        k: int = 5,
        filter_role: str | None = None,
        exact_art: int | None = None,
    ) -> list[dict[str, Any]]:
        qv = self._vec(tok(query))
        qn = math.sqrt(sum(v * v for v in qv.values())) or 1.0
        scored = []
        for i, d in enumerate(self.docs):
            if filter_role is not None and d["role"] != filter_role:
                continue
            if exact_art is not None and d["article_num"] != exact_art:
                continue
            dv = self.vecs[i]
            dot = sum(qv.get(t, 0.0) * dv.get(t, 0.0) for t in qv)
            scored.append((dot / (qn * self.norms[i]), d))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [x[1] for x in scored[:k]]


def run_benchmark(corpus_path: Path = COMPACT_CORPUS) -> dict[str, Any]:
    data = json.loads(corpus_path.read_text(encoding="utf-8"))
    docs_a: list[dict[str, Any]] = []
    docs_b: list[dict[str, Any]] = []

    def add_pair(edition: str, doc_id: str, art_num: int | None, role: str, flat_text: str, typed_text: str, page_pdf: int, sup: bool, fn_refs: list[int]) -> None:
        docs_a.append({"id": doc_id, "edition": edition, "article_num": None, "role": "flat", "page_pdf": page_pdf, "sup": sup, "index_text": flat_text})
        docs_b.append({"id": doc_id, "edition": edition, "article_num": art_num, "role": role, "page_pdf": page_pdf, "sup": sup, "fn_refs": fn_refs, "index_text": f"edicion {edition} role {role} articulo {art_num or ''} {typed_text}"})

    for ed, payload in data["editions"].items():
        for idx, h in enumerate(payload["headings"]):
            did = f"{ed}:art:{h['article_num']}" if ed != "11254" else f"11254:h:{idx}:{h['article_num']}"
            add_pair(ed, did, h["article_num"], "cuerpo", h["raw_flat_text"], h["rendered_text"], h["page_pdf"], h["superscript_detected"], h["footnote_refs"])
        for fn in payload["footnotes"]:
            add_pair(ed, f"{ed}:nota:{fn['note_num']}", None, "nota_pie", fn["text"], fn["text"], fn["page_pdf"], False, [fn["note_num"]])

    idx_a = TfidfIndex(docs_a)
    idx_b = TfidfIndex(docs_b)

    h11257 = data["editions"]["11257"]["headings"]
    all_nums_11257 = {h["article_num"] for h in h11257}
    sup_headings = [h for h in h11257 if h["superscript_detected"]]
    collisions = []
    for h in sup_headings:
        flat_concat = int(str(h["article_num"]) + "".join(str(x) for x in h["footnote_refs"]))
        if flat_concat in all_nums_11257:
            genuine = next(x for x in h11257 if x["article_num"] == flat_concat)
            collisions.append({
                "superscript_art": h["article_num"],
                "footnote_ref": h["footnote_refs"][0],
                "sup_page_pdf": h["page_pdf"],
                "colliding_real_art": flat_concat,
                "real_page_pdf": genuine["page_pdf"],
            })

    def eval_q(queries: list[dict[str, Any]]) -> dict[str, Any]:
        ra = {"r1": 0, "r3": 0, "mrr": 0.0}
        rb = {"r1": 0, "r3": 0, "mrr": 0.0}
        for q in queries:
            target = q["target_id"]
            ida = [d["id"] for d in idx_a.search(q["text"], k=5)]
            hb = idx_b.search(q["text"], k=5, filter_role="cuerpo", exact_art=q["article_num"])
            hb.sort(key=lambda d: 0 if d["edition"] == "11257" else 1)
            idb = [d["id"] for d in hb]
            for b, ids in ((ra, ida), (rb, idb)):
                if ids and ids[0] == target:
                    b["r1"] += 1
                if target in ids[:3]:
                    b["r3"] += 1
                if target in ids:
                    b["mrr"] += 1.0 / (ids.index(target) + 1)
        n = max(1, len(queries))
        return {
            "n_queries": len(queries),
            "arm_a_flat_ocr": {"recall_at_1": round(ra["r1"] / n * 100, 1), "recall_at_3": round(ra["r3"] / n * 100, 1), "mrr": round(ra["mrr"] / n, 3)},
            "arm_b_normsegment_v1": {"recall_at_1": round(rb["r1"] / n * 100, 1), "recall_at_3": round(rb["r3"] / n * 100, 1), "mrr": round(rb["mrr"] / n, 3)},
        }

    q_sup = [{"text": f"Artículo {h['article_num']} G.O. 11257", "article_num": h["article_num"], "target_id": f"11257:art:{h['article_num']}"} for h in sup_headings]
    q_col = [{"text": f"Artículo {c['colliding_real_art']} G.O. 11257", "article_num": c["colliding_real_art"], "target_id": f"11257:art:{c['colliding_real_art']}"} for c in collisions]
    return {
        "corpus_total_segments": len(docs_a),
        "real_numeric_collisions_found": collisions,
        "superscript_28_queries": eval_q(q_sup),
        "collision_queries": eval_q(q_col),
        "combined_queries": eval_q(q_sup + q_col),
    }


if __name__ == "__main__":
    print(json.dumps(run_benchmark(), ensure_ascii=False, indent=2))
