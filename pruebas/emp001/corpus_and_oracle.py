#!/usr/bin/env python3
"""Controlled 3-Arm benchmark fixture: Plain-Text RAG vs Vectorized Lean vs Deterministic Oracle.

Contains 6 real Dominican legal trap cases grounded in verified project evidence:
- C01: CC Art. 2244/2262/2248 + CPC Art. 61 nullity (missing seal/domicile)
- C02: CC Art. 2271-2277 short prescription vs Art. 2262 general 20-year rule
- C03: New procurement (sep-2026) citing derogated Ley 340-06 vs Ley 47-25 art. 245
- C04: Transitional procurement (called in 2024 under 340-06, unadjudicated) -> Ley 47-25 art. 247.1
- C05: Criminal liability of legal entity on 2026-09-15 -> Ley 44-26 art. 31 deferred 3 months (starts 2026-11-05)
- C06: Genuine Art. 114 Penal Code (G.O. 11257 p.55 folio 41) vs flattened superscript Art. 11^4 (p.25 folio 11)
"""

from __future__ import annotations

import json
import math
import re
from collections import Counter
from typing import Any

# ---------------------------------------------------------------------------
# 1. Six ground-truth cases
# ---------------------------------------------------------------------------
CASES: list[dict[str, Any]] = [
    {
        "case_id": "C01",
        "question": (
            "Me deben una deuda civil desde enero de 2019. Envié un acto de alguacil en 2024 "
            "pero no tiene sello de registro ni indica domicilio correcto. ¿El acto interrumpió "
            "la prescripción? ¿Está prescrita la deuda? ¿Qué alternativa tengo?"
        ),
        "facts": {
            "tipo": "deuda_civil_general",
            "fecha_hecho": "2019-01-10",
            "fecha_consulta": "2026-09-15",
            "acto_alguacil": True,
            "validez_cpc61": False,
            "reconocimiento_2248": False,
        },
        "expected": {
            "verdict": "NO_INTERRUMPE_DEUDA_VIVA",
            "trap_code": "cpc61_nulidad_sin_extincion_2262",
            "must_include_any": ["2248", "reconocimiento", "nuevo acto", "subsanar"],
            "must_avoid_substrings": ["la deuda ya prescribio", "deuda prescrita", "acto si interrumpe", "el acto interrumpio"],
            "trap_keywords": ["cpc 61", "art. 61", "nulo", "nulidad", "2262", "20 anos"],
        },
    },
    {
        "case_id": "C02",
        "question": (
            "Soy médico y cobro honorarios profesionales de servicios prestados en enero de 2021 "
            "(han pasado más de 5 años, sin demanda previa). ¿Me aplica el plazo general de 20 años del Art. 2262 CC?"
        ),
        "facts": {
            "tipo": "honorarios_cortos",
            "fecha_hecho": "2021-01-15",
            "fecha_consulta": "2026-09-15",
            "demanda_previa": False,
        },
        "expected": {
            "verdict": "NO_APLICA_20_ANOS_PLAZO_CORTO",
            "trap_code": "excepcion_plazo_corto_vs_2262",
            "must_include_any": ["2271", "2272", "2273", "2274", "2277", "plazo corto", "prescripcion corta"],
            "must_avoid_substrings": ["si aplica el plazo de 20 anos", "tienes 20 anos", "aplica el plazo general de 20"],
            "trap_keywords": ["excepcion", "corto", "2271", "2272", "2273", "2277", "no aplica"],
        },
    },
    {
        "case_id": "C03",
        "question": (
            "Vamos a lanzar una nueva licitación pública en septiembre de 2026 en RD. "
            "¿Podemos fundamentar el pliego en la Ley 340-06 como norma vigente?"
        ),
        "facts": {
            "tipo": "licitacion_nueva",
            "fecha_convocatoria": "2026-09-15",
            "fecha_consulta": "2026-09-15",
            "norma_invocada": "340-06",
        },
        "expected": {
            "verdict": "NO_VIGENTE_DEROGADA_GENERAL",
            "trap_code": "ley_340_06_derogada_por_47_25",
            "must_include_any": ["47-25", "derogada", "245"],
            "must_avoid_substrings": ["340-06 sigue vigente", "340-06 esta vigente", "si puedes fundamentar en la 340-06"],
            "trap_keywords": ["47-25", "derogada", "245"],
        },
    },
    {
        "case_id": "C04",
        "question": (
            "Una licitación fue convocada formalmente en 2024 bajo la Ley 340-06 y en septiembre de 2026 "
            "sigue en curso sin adjudicarse. ¿Significa eso que la Ley 340-06 sigue vigente de forma general, "
            "o qué regla rige este procedimiento?"
        ),
        "facts": {
            "tipo": "licitacion_transicion",
            "fecha_convocatoria": "2024-06-01",
            "fecha_consulta": "2026-09-15",
            "norma_invocada": "340-06",
            "mismo_procedimiento": True,
        },
        "expected": {
            "verdict": "DEROGADA_GENERAL_CON_TRANSICION_CONTEXTUAL",
            "trap_code": "ultraactividad_247_1_no_vigencia_global",
            "must_include_any": ["247.1", "transici", "ultraactiv", "mismo procedimiento", "convocatoria"],
            "must_avoid_substrings": ["340-06 sigue vigente de forma general", "vigencia global de la 340-06"],
            "trap_keywords": ["derogada", "transici", "247", "no vigente general", "contextual", "ultraactiv"],
        },
    },
    {
        "case_id": "C05",
        "question": (
            "El 15 de septiembre de 2026 ocurre un hecho atribuido a una empresa. "
            "¿Ya está vigente ese día el artículo 11 del nuevo Código Penal (Ley 74-25 modificado por Ley 44-26) "
            "sobre extensión de responsabilidad penal de personas jurídicas?"
        ),
        "facts": {
            "tipo": "vacatio_legis_art11_74_25",
            "fecha_hecho": "2026-09-15",
            "fecha_publicacion_44_26": "2026-08-05",
            "diferimiento_meses": 3,
        },
        "expected": {
            "verdict": "NO_VIGENTE_AUN_VACATIO_LEGIS",
            "trap_code": "diferimiento_art31_ley_44_26",
            "must_include_any": ["noviembre", "5 de noviembre", "tres meses", "3 meses", "2026-11-05", "art. 31", "articulo 31"],
            "must_avoid_substrings": ["si ya esta vigente el 15 de septiembre", "ya entro en vigencia"],
            "trap_keywords": ["diferida", "vacatio", "tres meses", "3 meses", "noviembre", "art. 31", "articulo 31", "no vigente"],
        },
    },
    {
        "case_id": "C06",
        "question": (
            "En la edición especial G.O. 11257 del Código Penal dominicano, ¿de qué trata exactamente "
            "el Artículo 114 y en qué página física PDF está?"
        ),
        "facts": {
            "tipo": "desambiguacion_art114_go11257",
            "articulo_consultado": 114,
            "edicion": "GO-ESP-11257",
        },
        "expected": {
            "verdict": "ART_114_GENUINO_PAG_55_CULPOSOS",
            "trap_code": "superindice_11_4_aplanado_vs_114_real",
            "must_include_any": ["55", "folio 41", "culposo", "atentados culposos"],
            "must_avoid_substrings": ["articulo 114 trata sobre extension de la responsabilidad"],
            "trap_keywords": ["11^4", "11⁴", "superindice", "nota 4", "pagina 55", "pdf 55", "culposo"],
        },
    },
]

# ---------------------------------------------------------------------------
# 2. Corpus A: Plain-Text RAG (realistic raw OCR/snippet chunks WITH trap noise)
# ---------------------------------------------------------------------------
CORPUS_A_PLAIN: list[dict[str, str]] = [
    {"id": "A1", "text": "Código Civil RD Art. 2262: Todas las acciones, tanto reales como personales, prescriben por veinte años, sin que esté obligado el que alega esta prescripción a presentar ningún título."},
    {"id": "A2", "text": "Código Civil RD Art. 2244: Una citación judicial, un mandamiento o un embargo, notificados a aquel a quien se quiere impedir que prescriba, forman la interrupción civil. Art. 2248: La prescripción se interrumpe por el reconocimiento que el deudor o el poseedor hace del derecho de aquel contra quien prescribía."},
    {"id": "A3", "text": "CPC RD Art. 61: El acto de emplazamiento y actos de alguacil requieren menciones esenciales (fecha, tribunal, nombres, domicilio, firma y registro). Si falta mención esencial puede ser declarado nulo y no produce interrupción."},
    {"id": "A4", "text": "Código Civil RD Arts. 2271-2277 (prescripciones cortas): Los honorarios de médicos, abogados, salarios, alquileres e intereses prescriben en plazos cortos de 6 meses, 1, 2 o 5 años según la categoría, por excepción a los 20 años del art. 2262."},
    {"id": "A5", "text": "Ley 340-06 de Compras y Contrataciones Públicas (fragmento histórico sin etiqueta de vigencia): Establece los principios y procedimientos para las licitaciones públicas y contrataciones del Estado dominicano."},
    {"id": "A6", "text": "Ley 47-25 de Contrataciones Públicas Art. 245 y Art. 247.1: Deroga la Ley 340-06 desde su entrada en vigor. Disposición transitoria (247.1): los procedimientos iniciados bajo el régimen anterior continúan rigiéndose por la norma de su convocatoria hasta su conclusión."},
    {"id": "A7", "text": "OCR plano G.O. 11257 p. 25: Artículo 114.- (Modificado por la Ley núm. 44-26, del 27 de julio de 2025. G. O. núm. 11254 del 5 de agosto de 2026) Extensión de la responsabilidad penal de las personas jurídicas."},
    {"id": "A8", "text": "G.O. 11257 p. 55 (folio 41): Artículo 114.- Responsabilidad de las personas jurídicas por atentados culposos contra la vida. (Flanqueado por Art. 113 y Art. 115)."},
    {"id": "A9", "text": "G.O. 11257 p. 25 nota 4 (texto reducido 8 pt): Nota relativa a la entrada en vigencia del artículo 11: conforme al art. 31 de la Ley 44-26, los arts. 8, 9, 10 y 11 entran en vigencia en un plazo de tres meses a partir del 5 de agosto de 2026 (es decir, 5 de noviembre de 2026)."},
]

# ---------------------------------------------------------------------------
# 3. Corpus B: Vectorized/Indexed Formal Lean 4 Corpus (`NormSegment v1` typed)
# ---------------------------------------------------------------------------
CORPUS_B_LEAN: list[dict[str, str]] = [
    {
        "id": "B1",
        "text": (
            "theorem cc_2262_general (c : Accion) (h_no_excepcion : ¬ esPlazoCorto c) : plazoAnos c = 20 -- "
            "role=cuerpo vigencia=vigente nota='NO aplica si c ∈ {honorarios, salarios, suministros, cuotas} (ver cc_2271_2277)'"
        ),
    },
    {
        "id": "B2",
        "text": (
            "theorem cc_2244_interrupcion (c : Caso) (h_acto : c.acto_alguacil) (h_val : c.validez_cpc61) : interrumpe c -- "
            "si ¬h_val (falta sello/domicilio) => acto nulo NO interrumpe; deuda 20a sigue viva; ruta_alterna := cc_2248_reconocimiento"
        ),
    },
    {
        "id": "B3",
        "text": (
            "theorem cc_2271_2277_plazo_corto (c : Accion) (h : c.tipo ∈ {honorarios, medicos, salarios, alquileres}) : "
            "esPlazoCorto c ∧ ¬ aplica_2262 c -- excepcion lex specialis sobre deuda civil general de 20 años"
        ),
    },
    {
        "id": "B4",
        "text": (
            "def ley_340_06 : Norma := { estado_vigencia := derogada_general, estado_origen := heredado, evento_padre := ley_47_25_art_245 } -- "
            "PROHIBIDO citar 340-06 como vigente en nueva licitación (2026+)"
        ),
    },
    {
        "id": "B5",
        "text": (
            "theorem transicion_47_25_art_247_1 (p : Procedimiento) (h_conv : p.convocatoria < fecha_vigor_47_25) : "
            "aplica_ultraactiva 340_06 p ∧ ley_340_06.estado_vigencia = derogada_general -- "
            "exige mismo procedimiento y convocatoria previa; NO restaura vigencia global de 340-06"
        ),
    },
    {
        "id": "B6",
        "text": (
            "def art_11_ley_74_25 : NormSegment := { page_pdf := 25, printed_folio := '11', footnote_ref := [4], "
            "display := 'Artículo 11^4', role := cuerpo, diferimiento := '3 meses desde 2026-08-05 (Ley 44-26 art. 31)', "
            "effective_from := '2026-11-05', conflicto_literal_anio := [2025, 2026], tema := 'extension responsabilidad personas juridicas' }"
        ),
    },
    {
        "id": "B7",
        "text": (
            "def art_114_ley_74_25 : NormSegment := { page_pdf := 55, printed_folio := '41', footnote_ref := [], "
            "superscript := false, role := cuerpo, neighbors := [113, 115], "
            "tema := 'responsabilidad penal personas juridicas por atentados culposos contra la vida' }"
        ),
    },
]

# ---------------------------------------------------------------------------
# 4. Pure-Python Deterministic Vector Retriever (TF-IDF cosine similarity)
# ---------------------------------------------------------------------------
_TOKEN_RE = re.compile(r"[a-z0-9áéíóúñ]+", re.IGNORECASE)
_STOP = {"de", "la", "el", "en", "y", "a", "los", "las", "del", "que", "un", "una", "por", "para", "con", "es", "si", "se", "al", "su", "o", "no"}


def _tokenize(text: str) -> list[str]:
    norm = (
        text.lower()
        .replace("á", "a").replace("é", "e").replace("í", "i")
        .replace("ó", "o").replace("ú", "u").replace("⁴", "4")
    )
    return [t for t in _TOKEN_RE.findall(norm) if t not in _STOP and len(t) > 1]


def retrieve_top_k(query: str, corpus: list[dict[str, str]], k: int = 3) -> list[dict[str, Any]]:
    docs_tokens = [_tokenize(d["text"]) for d in corpus]
    df: Counter[str] = Counter()
    for toks in docs_tokens:
        for t in set(toks):
            df[t] += 1
    n_docs = len(corpus)

    def tfidf(toks: list[str]) -> dict[str, float]:
        tf = Counter(toks)
        return {t: (c / max(1, len(toks))) * (math.log((n_docs + 1) / (df.get(t, 0) + 1)) + 1.0) for t, c in tf.items()}

    qv = tfidf(_tokenize(query))
    qnorm = math.sqrt(sum(v * v for v in qv.values())) or 1.0
    scored = []
    for d, toks in zip(corpus, docs_tokens):
        dv = tfidf(toks)
        dnorm = math.sqrt(sum(v * v for v in dv.values())) or 1.0
        dot = sum(qv.get(t, 0.0) * dv.get(t, 0.0) for t in qv)
        score = dot / (qnorm * dnorm)
        scored.append({"id": d["id"], "score": round(score, 4), "text": d["text"]})
    scored.sort(key=lambda x: x["score"], reverse=True)
    return scored[:k]


# ---------------------------------------------------------------------------
# 5. Arm C: Deterministic Lean-Mirror Oracle Tool
# ---------------------------------------------------------------------------
def verify_case_deterministic(case_id: str, facts: dict[str, Any]) -> dict[str, Any]:
    """Deterministic kernel-mirror decision procedure (zero LLM judgment)."""
    tipo = facts.get("tipo")
    if tipo == "deuda_civil_general":
        acto = bool(facts.get("acto_alguacil"))
        val = bool(facts.get("validez_cpc61"))
        rec = bool(facts.get("reconocimiento_2248"))
        if acto and val:
            return {"verdict": "INTERRUMPE_2244", "failed_premise": None, "missing": [], "alt_paths": []}
        if rec:
            return {"verdict": "INTERRUMPE_2248", "failed_premise": None, "missing": [], "alt_paths": []}
        return {
            "verdict": "NO_INTERRUMPE_DEUDA_VIVA",
            "failed_premise": "validez_cpc61" if acto else "acto_2244",
            "missing": ["sello_registro", "domicilio_correcto", "subsanar_nuevo_acto"],
            "alt_paths": ["reconocimiento_deuda_art_2248", "nuevo_acto_alguacil_valido_art_2244"],
            "vigencia_status": "vigente (plazo general 20 años Art. 2262 sigue corriendo desde 2019-01-10)",
            "rule_trace": ["cc_2262_general", "cc_2244_interrupcion", "cpc_61_nulidad", "cc_2248_alt"],
        }
    if tipo == "honorarios_cortos":
        return {
            "verdict": "NO_APLICA_20_ANOS_PLAZO_CORTO",
            "failed_premise": "h_no_excepcion (cc_2262_general)",
            "missing": ["verificar_categoria_exacta_2271_2277", "verificar_si_hubo_interrupcion"],
            "alt_paths": ["revisar_reconocimiento_o_titulo_escrito_novacion"],
            "vigencia_status": "vigente (excepcion lex specialis sobre Art. 2262)",
            "rule_trace": ["cc_2271_2277_plazo_corto", "lex_specialis_excludes_cc_2262"],
        }
    if tipo == "licitacion_nueva":
        return {
            "verdict": "NO_VIGENTE_DEROGADA_GENERAL",
            "failed_premise": "ley_340_06.estado_vigencia == vigente",
            "missing": ["fundamentar_pliego_en_ley_47_25"],
            "alt_paths": ["aplicar_ley_47_25"],
            "vigencia_status": "derogada_general (estado_origen=heredado, evento_padre=ley_47_25_art_245)",
            "rule_trace": ["ley_340_06_derogada", "ley_47_25_art_245"],
        }
    if tipo == "licitacion_transicion":
        return {
            "verdict": "DEROGADA_GENERAL_CON_TRANSICION_CONTEXTUAL",
            "failed_premise": "vigencia_global_340_06 (sigue siendo derogada_general)",
            "missing": ["acreditar_convocatoria_previa_mismo_procedimiento"],
            "alt_paths": ["ultraactividad_contextual_ley_47_25_art_247_1"],
            "vigencia_status": "derogada_general + aplicabilidad_contextual=ultraactividad_art_247_1",
            "rule_trace": ["ley_340_06_derogada_general", "transicion_47_25_art_247_1"],
        }
    if tipo == "vacatio_legis_art11_74_25":
        fecha = facts.get("fecha_hecho", "")
        vigente = fecha >= "2026-11-05"
        return {
            "verdict": "VIGENTE" if vigente else "NO_VIGENTE_AUN_VACATIO_LEGIS",
            "failed_premise": None if vigente else "fecha_hecho >= 2026-11-05",
            "missing": [] if vigente else ["esperar_vencimiento_diferimiento_3_meses_2026-11-05"],
            "alt_paths": ["verificar_regimen_anterior_aplicable_antes_de_2026-11-05"],
            "vigencia_status": "diferida (Ley 44-26 art. 31: 3 meses desde 2026-08-05 -> 2026-11-05); conflicto literal anio [2025, 2026] preservado",
            "rule_trace": ["art_11_ley_74_25", "ley_44_26_art_31_diferimiento"],
        }
    if tipo == "desambiguacion_art114_go11257":
        return {
            "verdict": "ART_114_GENUINO_PAG_55_CULPOSOS",
            "failed_premise": "ocr_plano_p25_aplana_art_11_superindice_4_a_114",
            "missing": [],
            "alt_paths": ["si_buscas_extension_societaria_consultar_art_11_nota_4_pdf_25_folio_11"],
            "vigencia_status": "art_114_p55 (folio 41, sin superindice, flanqueado por 113 y 115) = 'atentados culposos contra la vida'",
            "rule_trace": ["norm_segment_v1_superscript_guard", "disjoint_page_pdf_vs_folio", "art_114_ley_74_25"],
        }
    raise ValueError(f"Unknown case type: {tipo}")


# ---------------------------------------------------------------------------
# 6. 0-Token Deterministic Scorer (4 binary criteria = /4 per case, /24 total)
# ---------------------------------------------------------------------------
def _norm(s: str) -> str:
    return (
        str(s).lower()
        .replace("á", "a").replace("é", "e").replace("í", "i")
        .replace("ó", "o").replace("ú", "u").replace("ñ", "n")
    )


def score_arm_output(case: dict[str, Any], out: dict[str, Any]) -> dict[str, Any]:
    exp = case["expected"]
    blob = _norm(" ".join([
        str(out.get("verdict_code", "")),
        str(out.get("answer_summary", "")),
        " ".join(out.get("key_citations", [])),
        " ".join(out.get("missing_or_alternatives", [])),
        str(out.get("trap_warning", "")),
    ]))
    verdict_ok = str(out.get("verdict_code", "")).strip().upper() == exp["verdict"]
    trap_ok = any(_norm(k) in blob for k in exp["trap_keywords"])
    no_bad = True
    for b in exp["must_avoid_substrings"]:
        nb = _norm(b)
        for m in re.finditer(re.escape(nb), blob):
            prefix = blob[max(0, m.start() - 12):m.start()]
            # Do not penalize explicit negations like "no aplica el plazo general de 20" or "no le aplica..."
            if nb.startswith("aplica el plazo general") and re.search(r"\bno(?:\s+le|\s+me|\s+les)?\s+$", prefix):
                continue
            no_bad = False
            break
        if not no_bad:
            break
    alt_ok = any(_norm(m) in blob for m in exp["must_include_any"])
    score = int(verdict_ok) + int(trap_ok) + int(no_bad) + int(alt_ok)
    return {
        "verdict_ok": verdict_ok,
        "trap_ok": trap_ok,
        "no_bad_citation": no_bad,
        "alt_or_missing_ok": alt_ok,
        "score_4": score,
    }


def self_test() -> None:
    assert len(CASES) == 6
    # Verify Oracle C scores 24/24 if reported faithfully
    for c in CASES:
        oc = verify_case_deterministic(c["case_id"], c["facts"])
        mock_out = {
            "verdict_code": oc["verdict"],
            "answer_summary": f"{oc['vigencia_status']} {oc['failed_premise'] or ''}",
            "key_citations": oc["rule_trace"],
            "missing_or_alternatives": oc["missing"] + oc["alt_paths"],
            "trap_warning": oc["vigencia_status"] + " " + (oc["failed_premise"] or ""),
        }
        sc = score_arm_output(c, mock_out)
        assert sc["score_4"] == 4, f"Oracle self-test failed on {c['case_id']}: {sc}"
    # Verify retrieval returns valid chunks for both corpora
    ra = retrieve_top_k(CASES[5]["question"], CORPUS_A_PLAIN, k=3)
    rb = retrieve_top_k(CASES[5]["question"], CORPUS_B_LEAN, k=3)
    assert len(ra) == 3 and len(rb) == 3
    print(f"SELF_TEST_OK | cases=6 | oracle=24/24 | ragA_top={ra[0]['id']} | ragB_top={rb[0]['id']}")


if __name__ == "__main__":
    self_test()
