import Suplemento
import CanonicoBase
import CanonicoFibra

namespace CensoCanonico
open LexLean.Procedencia LexLean.Procedencia.Suplemento
set_option autoImplicit false

theorem histogramaA_pos : ∀ n ∈ histogramaA, 0 < n := by
  intro n hn
  simp [histogramaA] at hn
  omega

theorem histogramaA_totales : histogramaA.length = 66 ∧
    totalFilas histogramaA = 240 ∧ filasAmbiguasEsperadas histogramaA = 232 := by
  constructor
  · simp [histogramaA]
  constructor <;> simp [histogramaA, totalFilas, filasAmbiguasEsperadas]

theorem histogramaA_claves : (clases histogramaA).length = 66 := by
  simp [clases, histogramaA]

theorem histogramaA_filas : (censo histogramaA).length = 240 := by
  rw [censo_length]
  exact histogramaA_totales.2.1

theorem histogramaA_ambiguedades :
    abstencionesObligatorias (censo histogramaA) Prod.fst = 232 := by
  rw [show censo histogramaA = filasDesde 0 histogramaA by rfl]
  rw [ambiguedades_filasDesde]
  exact histogramaA_totales.2.2

theorem A_sin_abstencion_min_174
    (r : Nat → Option (Nat × Nat))
    (hr : abstenciones (censo histogramaA) Prod.fst r = 0) :
    174 ≤ errores (censo histogramaA) Prod.fst r := by
  have hkeys := cota_enumerada (censo histogramaA) Prod.fst (clases histogramaA) r
    (censo_nodup histogramaA) (enumera_clases histogramaA histogramaA_pos)
  have htotal := cuenta_total (censo histogramaA) Prod.fst r
  have hrows := histogramaA_filas
  have hcount := histogramaA_claves
  omega

theorem A_sin_error_min_232
    (r : Nat → Option (Nat × Nat))
    (hr : SinErrores (censo histogramaA) Prod.fst r) :
    232 ≤ abstenciones (censo histogramaA) Prod.fst r := by
  have h := cota_abstenciones_sin_errores (censo histogramaA) Prod.fst r
    (censo_nodup histogramaA) hr
  rw [histogramaA_ambiguedades] at h
  exact h

/-- La estrategia que escoge el primer representante alcanza las dos cifras. -/
theorem A_primero_exacto :
    abstenciones (censo histogramaA) Prod.fst (primero (censo histogramaA) Prod.fst) = 0 ∧
    errores (censo histogramaA) Prod.fst (primero (censo histogramaA) Prod.fst) = 174 := by
  have hn := primero_no_abstiene (censo histogramaA) Prod.fst
  have hk := primero_alcanza_cota (censo histogramaA) Prod.fst (clases histogramaA)
    (censo_nodup histogramaA) (enumera_clases histogramaA histogramaA_pos)
  have ht := cuenta_total (censo histogramaA) Prod.fst (primero (censo histogramaA) Prod.fst)
  have hrows := histogramaA_filas
  have hcount := histogramaA_claves
  exact ⟨hn, by omega⟩

/-- Responder sólo en grupos unitarios también alcanza el límite. -/
theorem A_seguro_exacto :
    SinErrores (censo histogramaA) Prod.fst (seguro (censo histogramaA) Prod.fst) ∧
    abstenciones (censo histogramaA) Prod.fst (seguro (censo histogramaA) Prod.fst) = 232 :=
  ⟨seguro_sin_errores _ _, (seguro_alcanza_cota _ _).trans histogramaA_ambiguedades⟩

theorem tamano_acotado (c k m : Nat) (ns : List Nat) (h : ∀ t ∈ ns, t ≤ m) :
    (fibra (filasDesde c ns) Prod.fst k).length ≤ m := by
  induction ns generalizing c with
  | nil => simp [filasDesde, fibra]
  | cons t ts ih =>
    by_cases e : k = c
    · subst k
      rw [fibra_filasDesde_head, bloque_length]
      exact h t (by simp)
    · rw [fibra_filasDesde_other _ _ _ _ e]
      exact ih (c + 1) (fun n hn => h n (by simp [hn]))

theorem tamano_presente (c m : Nat) (ns : List Nat) (h : m ∈ ns) :
    ∃ k, c ≤ k ∧ (fibra (filasDesde c ns) Prod.fst k).length = m := by
  induction ns generalizing c with
  | nil => simp at h
  | cons t ts ih =>
    rcases List.mem_cons.mp h with he | ht
    · exact ⟨c, Nat.le_refl c, by rw [fibra_filasDesde_head, bloque_length, he]⟩
    · obtain ⟨k,hk,eq⟩ := ih (c + 1) ht
      exact ⟨k, by omega, by rw [fibra_filasDesde_other _ _ _ _ (by omega), eq]⟩

theorem A_tres_bits_imposibles :
    ¬ ReconstruccionCon (censo histogramaA) Prod.fst (2^3) := by
  obtain ⟨k,_,hf⟩ := tamano_presente 0 16 histogramaA (by simp [histogramaA])
  exact tres_bits_imposibles _ _ (censo_nodup histogramaA) k (by
    change 16 ≤ (fibra (filasDesde 0 histogramaA) Prod.fst k).length
    rw [hf]
    exact Nat.le_refl 16)

theorem A_cuatro_bits_suficientes :
    ReconstruccionCon (censo histogramaA) Prod.fst (2^4) := by
  apply cuatro_bits_suficientes
  intro k
  exact tamano_acotado 0 k 16 histogramaA (by
    intro t ht
    simp [histogramaA] at ht
    omega)

end CensoCanonico
