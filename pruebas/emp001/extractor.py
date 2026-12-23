#!/usr/bin/env python3
"""Superscript-preserving PDF extractor & OCR sequence guard for RD Gaceta Oficial.

Built from measured PyMuPDF span geometry on official G.O. Especial núm. 11257
(SHA-256: 9286dc66b06b8c5eaefc5bec5c1d5a8f40442e855b13986999d195a4d41fe9f7).

Key guarantees:
1. Geometric + flag superscript detection (`fitz` bit 0 OR smaller font + raised baseline).
2. Disjoint `page_pdf` (1-indexed physical PDF page) and `printed_folio` (footer numeral).
3. Disjoint `role="cuerpo"` (article body) and `role="nota_pie"` (footnotes / editorial notes).
4. Verbatim preservation of conflicting printed dates/years (e.g. `2025` vs `2026`) with role tags.
5. Flattened-OCR guard: flags suspect jumps (e.g. `9 -> 103 -> 114 -> 12`) as
   `sospecha_superindice_aplanado` WITHOUT heuristically stripping the last digit,
   while accepting genuine consecutive sequences (`113 -> 114 -> 115`).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import fitz  # PyMuPDF

EXPECTED_GO_11257_SHA256 = (
    "9286dc66b06b8c5eaefc5bec5c1d5a8f40442e855b13986999d195a4d41fe9f7"
)

_ART_HEADING_RE = re.compile(
    r"^\s*Art[íi]culo\s+(\d+)", re.IGNORECASE
)
_FOOTNOTE_START_RE = re.compile(r"^(\d{1,3})$")
_MOD_DATE_RE = re.compile(
    r"Ley\s+n[úu]m\.?\s*(\d+-\d+)(?:(?:(?!Decreto-Ley|Considerando|Código\s+Penal\s+de\s+la\s+República\s+Dominicana,\s+promulgado).){0,150}?)"
    r",\s*del\s+(\d{1,2}\s+de\s+[a-záéíóú]+\s+de\s+(\d{4}))",
    re.IGNORECASE,
)


@dataclass
class ArticleHeading:
    article_num: int
    footnote_refs: list[int]
    raw_flat_text: str
    rendered_text: str
    page_pdf: int
    printed_folio: str | None
    role: str = "cuerpo"
    superscript_detected: bool = False
    has_editorial_note: bool = False
    line_bbox: list[float] = field(default_factory=list)


@dataclass
class FootnoteRecord:
    note_num: int
    page_pdf: int
    printed_folio: str | None
    role: str
    text: str
    is_original_text_note: bool = False


@dataclass
class DateMention:
    law_ref: str
    date_literal: str
    year_literal: int
    page_pdf: int
    printed_folio: str | None
    role: str
    context_excerpt: str


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def is_superscript_span(
    span: dict[str, Any], base_size: float, base_origin_y: float
) -> bool:
    """Detect raised footnote markers via PyMuPDF flag bit 0 OR geometry."""
    txt = span.get("text", "").strip()
    if not txt or not txt.isdigit():
        return False
    size = float(span.get("size", base_size))
    origin_y = float(span.get("origin", (0.0, base_origin_y))[1])
    flags = int(span.get("flags", 0))

    flag_sup = bool(flags & 1)
    geom_sup = size <= base_size * 0.82 and (base_origin_y - origin_y) >= 1.8
    return flag_sup or geom_sup


def extract_printed_folio(page: fitz.Page) -> str | None:
    """Extract centered footer folio (e.g. '11', '41', 'i') disjoint from PDF page."""
    height = float(page.rect.height)
    d = page.get_text("dict")
    candidates: list[tuple[float, str]] = []
    for b in d.get("blocks", []):
        if b.get("type") != 0:
            continue
        for l in b.get("lines", []):
            y0 = float(l["bbox"][1])
            if y0 < height * 0.88:
                continue
            txt = "".join(s.get("text", "") for s in l.get("spans", [])).strip()
            if re.fullmatch(r"\d{1,4}|[ivxlcdm]{1,6}", txt, re.IGNORECASE):
                candidates.append((y0, txt))
    if not candidates:
        return None
    candidates.sort(key=lambda t: t[0], reverse=True)
    return candidates[0][1]


def _classify_line_role(spans: list[dict[str, Any]], line_y0: float, page_h: float) -> str:
    """Separate normative body (`cuerpo`) from footnote region (`nota_pie`)."""
    non_empty = [s for s in spans if s.get("text", "").strip()]
    if not non_empty:
        return "otro"
    max_size = max(float(s.get("size", 0.0)) for s in non_empty)
    full_text = "".join(s.get("text", "") for s in non_empty).strip()

    # In G.O. RD layout, footnotes use <= 9.0 pt font (vs 12 pt article body)
    # and sit in the lower portion or begin with a raised note marker.
    if max_size <= 9.2 and (
        line_y0 >= page_h * 0.40
        or re.match(r"^(Nota\s+relativa|\d{1,3}\s+[A-ZÁÉÍÓÚ])", full_text)
    ):
        return "nota_pie"
    return "cuerpo"


def _parse_article_heading_from_line(
    spans: list[dict[str, Any]],
    page_pdf: int,
    printed_folio: str | None,
    line_bbox: list[float],
) -> ArticleHeading | None:
    non_empty = [s for s in spans if s.get("text", "")]
    if not non_empty:
        return None

    raw_flat = "".join(s.get("text", "") for s in non_empty).strip()
    if not _ART_HEADING_RE.match(raw_flat):
        return None

    # Find first span containing 'Artículo'
    first_idx = None
    for idx, s in enumerate(non_empty):
        if re.search(r"Art[íi]culo", s.get("text", ""), re.IGNORECASE):
            first_idx = idx
            break
    if first_idx is None:
        return None

    lead = non_empty[first_idx]
    lead_text = lead.get("text", "")
    base_size = float(lead.get("size", 12.0))
    base_origin_y = float(lead.get("origin", (0.0, 0.0))[1])

    # Only treat bold/heading article starts as headings (ignore prose mentions inside body)
    if not (int(lead.get("flags", 0)) & 16):
        return None

    m_lead = re.match(r"^\s*Art[íi]culo\s+(\d*)", lead_text, re.IGNORECASE)
    if not m_lead:
        return None

    art_digits = m_lead.group(1)
    footnote_refs: list[int] = []
    rendered_parts: list[str] = []
    sup_detected = False

    # Case where the digits finish in the very next non-superscript span
    idx = first_idx + 1
    seen_delimiter = bool(re.match(r"^\s*Art[íi]culo\s+\d+\s*[.\-–—]", lead_text, re.IGNORECASE))
    if not seen_delimiter:
        while idx < len(non_empty):
            s = non_empty[idx]
            stxt = s.get("text", "")
            stripped = stxt.strip()
            if not stripped:
                idx += 1
                continue
            if is_superscript_span(s, base_size, base_origin_y):
                footnote_refs.append(int(stripped))
                sup_detected = True
                idx += 1
                continue
            if not art_digits and re.match(r"^\d+$", stripped):
                art_digits += stripped
                idx += 1
                continue
            # Require article delimiter (e.g. '.-', '.', '–') immediately after digits + optional superscripts
            if re.match(r"^\s*(?:[.\-–—º°])", stxt):
                seen_delimiter = True
                break
            # If digits continued normally without superscript (rare split kerning)
            if re.match(r"^\d+\s*[.\-–—]", stxt):
                digits_m = re.match(r"^(\d+)", stxt)
                if digits_m:
                    art_digits += digits_m.group(1)
                    seen_delimiter = True
                    break
            break

    if not art_digits or not seen_delimiter:
        return None

    article_num = int(art_digits)
    # Build human-readable rendered heading keeping superscripts visually explicit
    for i, s in enumerate(non_empty):
        stxt = s.get("text", "")
        if i >= first_idx and i < idx and is_superscript_span(s, base_size, base_origin_y):
            rendered_parts.append(f"^{stxt.strip()}")
        else:
            rendered_parts.append(stxt)

    return ArticleHeading(
        article_num=article_num,
        footnote_refs=footnote_refs,
        raw_flat_text=raw_flat,
        rendered_text="".join(rendered_parts).strip(),
        page_pdf=page_pdf,
        printed_folio=printed_folio,
        role="cuerpo",
        superscript_detected=sup_detected,
        line_bbox=[round(float(x), 1) for x in line_bbox],
    )


def extract_pdf(pdf_path: Path) -> dict[str, Any]:
    doc = fitz.open(str(pdf_path))
    headings: list[ArticleHeading] = []
    footnotes: list[FootnoteRecord] = []
    date_mentions: list[DateMention] = []

    for p_idx in range(len(doc)):
        page_pdf = p_idx + 1
        page = doc[p_idx]
        page_h = float(page.rect.height)
        folio = extract_printed_folio(page)
        d = page.get_text("dict")

        current_note: FootnoteRecord | None = None
        page_text_cuerpo_chunks: list[str] = []
        page_text_nota_chunks: list[str] = []

        for b in d.get("blocks", []):
            if b.get("type") != 0:
                continue
            block_lines = b.get("lines", [])
            if not block_lines:
                continue

            # Skip leading whitespace-only divider lines (common before G.O. footnotes)
            non_empty_lines = [
                l for l in block_lines
                if "".join(s.get("text", "") for s in l.get("spans", [])).strip()
            ]
            if not non_empty_lines:
                continue

            # Detect start of a footnote block (e.g. small raised marker span '3' or '4')
            first_spans = [s for s in non_empty_lines[0].get("spans", []) if s.get("text", "")]
            first_line_y0 = float(non_empty_lines[0]["bbox"][1])
            block_role = _classify_line_role(first_spans, first_line_y0, page_h)

            if block_role == "nota_pie":
                block_text = " ".join(
                    "".join(s.get("text", "") for s in l.get("spans", [])).strip()
                    for l in non_empty_lines
                ).strip()
                page_text_nota_chunks.append(block_text)

                lead_non_empty = [s for s in first_spans if s.get("text", "").strip()]
                note_num: int | None = None
                if lead_non_empty:
                    s0 = lead_non_empty[0]
                    t0 = s0.get("text", "").strip()
                    if _FOOTNOTE_START_RE.match(t0) and float(s0.get("size", 8.0)) <= 6.8:
                        note_num = int(t0)
                    elif len(lead_non_empty) >= 2 and _FOOTNOTE_START_RE.match(t0):
                        y0_s0 = float(s0.get("origin", (0, 0))[1])
                        y0_s1 = float(lead_non_empty[1].get("origin", (0, 0))[1])
                        if y0_s1 - y0_s0 >= 1.5:
                            note_num = int(t0)

                if note_num is not None:
                    current_note = FootnoteRecord(
                        note_num=note_num,
                        page_pdf=page_pdf,
                        printed_folio=folio,
                        role="nota_pie",
                        text=block_text,
                        is_original_text_note="texto original" in block_text.lower(),
                    )
                    footnotes.append(current_note)
                elif current_note is not None:
                    current_note.text += "\n" + block_text
                continue

            # Normative body block
            current_note = None
            block_text_lines: list[str] = []
            li = 0
            while li < len(block_lines):
                l = block_lines[li]
                spans = list(l.get("spans", []))
                line_text = "".join(s.get("text", "") for s in spans).strip()
                if line_text:
                    block_text_lines.append(line_text)
                bbox = list(l.get("bbox", []))
                # Handle same-baseline/tab-split heading: 'Artículo ' | '174.- ' (GO-ORD-11208 p.65)
                if re.fullmatch(r"Art[íi]culo", line_text, re.IGNORECASE) and li + 1 < len(block_lines):
                    l_next = block_lines[li + 1]
                    next_spans = list(l_next.get("spans", []))
                    next_text = "".join(s.get("text", "") for s in next_spans).strip()
                    same_baseline = abs(float(l_next["bbox"][1]) - float(l["bbox"][1])) <= 3.0
                    if next_text and same_baseline and re.match(r"^\d+", next_text):
                        spans = spans + next_spans
                        bbox = [
                            min(bbox[0], l_next["bbox"][0]),
                            min(bbox[1], l_next["bbox"][1]),
                            max(bbox[2], l_next["bbox"][2]),
                            max(bbox[3], l_next["bbox"][3]),
                        ]
                        block_text_lines.append(next_text)
                        li += 1
                h = _parse_article_heading_from_line(spans, page_pdf, folio, bbox)
                if h is not None:
                    headings.append(h)
                li += 1

            if block_text_lines:
                page_text_cuerpo_chunks.append(" ".join(block_text_lines))

        # Preserve verbatim dates/years per role without inferring legal validity
        page_role_default = "presentacion" if page_pdf <= 3 else "cuerpo"
        for role_label, chunks in (
            (page_role_default, page_text_cuerpo_chunks),
            ("nota_pie", page_text_nota_chunks),
        ):
            joined = " ".join(chunks)
            for m in _MOD_DATE_RE.finditer(joined):
                date_mentions.append(
                    DateMention(
                        law_ref=m.group(1),
                        date_literal=m.group(2),
                        year_literal=int(m.group(3)),
                        page_pdf=page_pdf,
                        printed_folio=folio,
                        role=role_label,
                        context_excerpt=m.group(0)[:220],
                    )
                )

    # Mark headings that have a matching footnote marker on the same page
    notes_by_page: dict[int, set[int]] = {}
    for fn in footnotes:
        notes_by_page.setdefault(fn.page_pdf, set()).add(fn.note_num)
    for h in headings:
        if any(r in notes_by_page.get(h.page_pdf, set()) for r in h.footnote_refs):
            h.has_editorial_note = True

    # Run OCR-style anomaly check on the extracted sequence (must be 0 anomalies!)
    sequence_audit = validate_ocr_sequence([h.article_num for h in headings])

    # Summarize conflicting literal years per law_ref (do NOT resolve automatically)
    years_by_law: dict[str, list[int]] = {}
    for dm in date_mentions:
        years_by_law.setdefault(dm.law_ref, [])
        if dm.year_literal not in years_by_law[dm.law_ref]:
            years_by_law[dm.law_ref].append(dm.year_literal)
    conflicting_years = {
        law: sorted(yrs) for law, yrs in years_by_law.items() if len(yrs) > 1
    }

    return {
        "source_pdf": str(pdf_path),
        "sha256": sha256_file(pdf_path),
        "total_pages_pdf": len(doc),
        "kpis": {
            "total_article_headings": len(headings),
            "superscript_headings_preserved": sum(1 for h in headings if h.superscript_detected),
            "unique_article_numbers": len({h.article_num for h in headings}),
            "total_footnotes_separated": len(footnotes),
            "original_text_notes_separated": sum(1 for f in footnotes if f.is_original_text_note),
            "ocr_sequence_anomalies": len(sequence_audit),
            "date_mentions_preserved": len(date_mentions),
            "laws_with_literal_year_conflicts": conflicting_years,
        },
        "sequence_anomalies": sequence_audit,
        "headings": [asdict(h) for h in headings],
        "footnotes": [asdict(fn) for fn in footnotes],
        "date_mentions": [asdict(dm) for dm in date_mentions],
    }


def validate_ocr_sequence(article_nums: list[int]) -> list[dict[str, Any]]:
    """Detect flattened superscript anomalies WITHOUT stripping digits heuristically.

    Example: `[9, 103, 114, 12]` flags `103` and `114` as `sospecha_superindice_aplanado`
    because removing the trailing digit fits smoothly between neighbors, while
    `[113, 114, 115]` passes cleanly with zero flags.
    """
    anomalies: list[dict[str, Any]] = []
    for i, cur in enumerate(article_nums):
        prev_n = article_nums[i - 1] if i > 0 else None
        next_n = article_nums[i + 1] if i + 1 < len(article_nums) else None

        # Check normal forward monotonicity first: genuine `113 -> 114 -> 115`
        fits_prev = prev_n is None or (cur == prev_n + 1)
        fits_next = next_n is None or (next_n == cur + 1)
        if fits_prev and fits_next:
            continue

        # Flag only if strictly inconsistent with BOTH neighbors (or large jump)
        # AND could be a flattened 1- or 2-digit superscript.
        prev_ok = prev_n is None or (prev_n < cur <= prev_n + 3)
        next_ok = next_n is None or (cur < next_n <= cur + 3)
        if prev_ok and next_ok:
            continue

        candidate_bases: list[int] = []
        s = str(cur)
        for drop in (1, 2):
            if len(s) > drop:
                base = int(s[:-drop])
                if prev_n is not None and next_n is not None and prev_n < base < next_n:
                    candidate_bases.append(base)
                elif prev_n is not None and base == prev_n + 1:
                    candidate_bases.append(base)
                elif next_n is not None and base == next_n - 1:
                    candidate_bases.append(base)

        if candidate_bases:
            anomalies.append(
                {
                    "index": i,
                    "observed_num": cur,
                    "prev_num": prev_n,
                    "next_num": next_n,
                    "candidate_base_unverified": sorted(set(candidate_bases)),
                    "status": "sospecha_superindice_aplanado",
                    "action": "requiere_cotejo_geometrico_o_visual_no_truncar",
                }
            )
    return anomalies


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract RD Gaceta Oficial PDF preserving superscripts.")
    parser.add_argument("pdf", type=Path, help="Path to PDF file")
    parser.add_argument("--out", type=Path, default=None, help="Output JSON report path")
    args = parser.parse_args()

    result = extract_pdf(args.pdf)
    if args.out is not None:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result["kpis"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
