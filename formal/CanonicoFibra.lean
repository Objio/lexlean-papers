import CanonicoBase

namespace CensoCanonico
open LexLean.Procedencia

theorem fibra_bloque_ne (clase tamaño clave : Nat) (h : clave ≠ clase) :
    fibra (bloque clase tamaño) Prod.fst clave = [] := by
  unfold fibra bloque
  rw [List.filter_map]
  have hdrop : List.filter ((fun fila : Nat × Nat => decide (fila.1 = clave)) ∘
      (fun posicion => (clase, posicion))) (List.range tamaño) = [] := by
    apply List.filter_eq_nil_iff.mpr
    intro posicion _
    simp only [Function.comp_apply, decide_eq_true_eq]
    intro heq
    exact h heq.symm
  rw [hdrop]
  rfl

theorem fibra_filasDesde_head (clase tamaño : Nat) (resto : List Nat) :
    fibra (filasDesde clase (tamaño :: resto)) Prod.fst clase = bloque clase tamaño := by
  have htail : fibra (filasDesde (clase + 1) resto) Prod.fst clase = [] := by
    apply List.filter_eq_nil_iff.mpr
    intro fila hfila
    simp only [fibra, decide_eq_true_eq]
    intro heq
    have hlow := filasDesde_fst_ge (clase + 1) resto hfila
    omega
  change List.filter (fun fila : Nat × Nat => decide (fila.1 = clase))
      (bloque clase tamaño ++ filasDesde (clase + 1) resto) = bloque clase tamaño
  rw [List.filter_append]
  have hblock : List.filter (fun fila : Nat × Nat => decide (fila.1 = clase))
      (bloque clase tamaño) = bloque clase tamaño := by
    apply List.filter_eq_self.mpr
    intro fila hfila
    rcases List.mem_map.mp hfila with ⟨posicion, _, heq⟩
    subst fila
    simp
  rw [hblock]
  have htail' : List.filter (fun fila : Nat × Nat => decide (fila.1 = clase))
      (filasDesde (clase + 1) resto) = [] := by
    simpa [fibra] using htail
  rw [htail']
  simp

theorem fibra_filasDesde_other (clase tamaño : Nat) (resto : List Nat)
    (clave : Nat) (hne : clave ≠ clase) :
    fibra (filasDesde clase (tamaño :: resto)) Prod.fst clave =
      fibra (filasDesde (clase + 1) resto) Prod.fst clave := by
  unfold fibra
  rw [filasDesde, List.filter_append]
  have hblock : List.filter (fun fila : Nat × Nat => decide (fila.1 = clave))
      (bloque clase tamaño) = [] := by
    simpa [fibra] using fibra_bloque_ne clase tamaño clave hne
  rw [hblock]
  rfl

theorem ambigua_filasDesde_tail (clase tamaño : Nat) (resto : List Nat)
    {fila : Nat × Nat} (hfila : fila ∈ filasDesde (clase + 1) resto) :
    ambigua (filasDesde clase (tamaño :: resto)) Prod.fst fila =
      ambigua (filasDesde (clase + 1) resto) Prod.fst fila := by
  have hlow := filasDesde_fst_ge (clase + 1) resto hfila
  have hne : fila.1 ≠ clase := by omega
  simp [ambigua, fibra_filasDesde_other clase tamaño resto fila.1 hne]

theorem ambiguedades_filasDesde (clase : Nat) (multiplicidades : List Nat) :
    abstencionesObligatorias (filasDesde clase multiplicidades) Prod.fst =
      filasAmbiguasEsperadas multiplicidades := by
  induction multiplicidades generalizing clase with
  | nil => rfl
  | cons tamaño resto ih =>
      change List.countP (ambigua (filasDesde clase (tamaño :: resto)) Prod.fst)
          (bloque clase tamaño ++ filasDesde (clase + 1) resto) = _
      rw [List.countP_append]
      have hhead : List.countP (ambigua (filasDesde clase (tamaño :: resto)) Prod.fst)
          (bloque clase tamaño) = if 1 < tamaño then tamaño else 0 := by
        calc
          List.countP (ambigua (filasDesde clase (tamaño :: resto)) Prod.fst)
              (bloque clase tamaño) =
            List.countP (fun _ : Nat × Nat => decide (1 < tamaño)) (bloque clase tamaño) := by
              apply List.countP_congr
              intro fila hfila
              rcases List.mem_map.mp hfila with ⟨posicion, _, heq⟩
              subst fila
              simp [ambigua, fibra_filasDesde_head, bloque_length]
          _ = if 1 < tamaño then tamaño else 0 := by
            by_cases h : 1 < tamaño <;> simp [h, bloque]
      have htail : List.countP (ambigua (filasDesde clase (tamaño :: resto)) Prod.fst)
          (filasDesde (clase + 1) resto) =
        List.countP (ambigua (filasDesde (clase + 1) resto) Prod.fst)
          (filasDesde (clase + 1) resto) := by
        apply List.countP_congr
        intro fila hfila
        simp [ambigua_filasDesde_tail clase tamaño resto hfila]
      rw [hhead, htail]
      have hrest : List.countP (ambigua (filasDesde (clase + 1) resto) Prod.fst)
          (filasDesde (clase + 1) resto) = filasAmbiguasEsperadas resto := by
        simpa [abstencionesObligatorias] using ih (clase + 1)
      rw [hrest]
      simp [filasAmbiguasEsperadas]


end CensoCanonico
