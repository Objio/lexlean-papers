# LEXLEAN-EMP-001 · Colisiones Numéricas por Superíndices Aplanados en Gacetas Oficiales y Rescate con `NormSegment v1`

**Autor:** Gilberto Objío Subero · 424 IA Labs  
**Estado:** Borrador listo para revisión y publicación en `Objio/lexlean-papers` (reproducible con `0` tokens LLM, `$0.00`).

## Resumen Ejecutivo

Al auditar tres ediciones oficiales completas de la República Dominicana (`304` páginas PDF, `856` segmentos verificados por `SHA-256`), demostramos un modo silencioso de corrupción en sistemas RAG jurídicos: **la extracción/OCR plano aplana superíndices de llamadas a nota al pie y los concatena al número de artículo**, generando **4 colisiones numéricas reales** en el nuevo Código Penal (`G.O. Especial 11257`) que pisan otros artículos vigentes del mismo cuerpo normativo (`8¹ → 81`, `9² → 92`, `10³ → 103`, `11⁴ → 114`).

## Hallazgos Verificados

1. **Paridad y aparato crítico (`304` páginas oficiales):**
   - `GO-ORD-11208` (`118` p.): `393/393` artículos (corrigiendo corte de línea `'Artículo \n174.- '` en PDF p. 65).
   - `GO-ESP-11257` (`127` p.): `393/393` artículos, `28/28` encabezados con superíndice preservados, `28/28` notas al pie separadas (`26` de *texto original*) y conflicto literal de año preservado (`Ley 44-26`: `2025` en p. 25 vs. `2026` en p. 2).
   - `GO-ORD-11254` (`59` p.): `42` encabezados (`31` únicos, `0` anomalías).
2. **Cuatro colisiones reales descubiertas (`G.O. 11257`):**
   - `Art. 8¹` (PDF p. 22) ↔ `Art. 81` (*Beneficiarios de la rehabilitación*, PDF p. 43).
   - `Art. 9²` (PDF p. 24) ↔ `Art. 92` (*Homicidio agravado*, PDF p. 48).
   - `Art. 10³` (PDF p. 25) ↔ `Art. 103` (*Daños por sustancias químicas*, PDF p. 52).
   - `Art. 11⁴` (PDF p. 25) ↔ `Art. 114` (*Atentados culposos personas jurídicas*, PDF p. 55).
3. **Impacto en recuperación a escala real (`N = 856`, `0` tokens LLM):**
   - **OCR plano (Brazo A):** `Recall@1 = 3.1%` (`1/32`), `Recall@3 = 12.5%`, `MRR = 0.073` (`25.0%` en las `4` colisiones puras).
   - **`NormSegment v1` tipado (Brazo B):** `Recall@1 = 100.0%` (`32/32`), `Recall@3 = 100.0%`, `MRR = 1.000`.
4. **Economía de formalización Lean (`421` segmentos `11257`):**
   - `421/421` round-trips `SHA-256` verificados; payload fuente Lean reducido **`81,033 → 28,282 B` (`-65.1%`)**; texto embebido **`84.04% → 0.0%`**.
5. **Validación lógica (piloto controlado A/B/C, `18` ensayos `flash_lite`):**
   - Veredicto exacto: `A = 5/6`, `B = 5/6`, **`C (Oráculo determinista) = 6/6 (100%)`**.

## Límites Declarados (Anti-Sobreafirmación)

- La integridad `SHA-256` (`421/421`) prueba preservación de bytes, **no** equivalencia semántica `NL → FL` (pendiente de evaluación ciega humana).
- El estrés `N = 856` usa TF-IDF determinista; la comparación contra embeddings densos comerciales queda como trabajo siguiente.
- No se resuelve vigencia por inferencia ante discrepancias literales de fuente (`2025` vs. `2026`).

## Reproducción (`$0.00`, `0` tokens LLM)

Ver comandos exactos y huellas `SHA-256` en [`artifact.json`](./artifact.json).

### Ejecución rápida tras `git clone`

```bash
python -m unittest discover -s pruebas/emp001 -p "test_*.py" -v
python pruebas/emp001/verify_artifact.py
python pruebas/emp001/oracle_cli.py collision 114
```
