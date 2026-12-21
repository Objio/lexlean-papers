import Procedencia

namespace LexLean.Procedencia.Suplemento
open LexLean.Procedencia
set_option autoImplicit false

variable {α β γ : Type}

def InyectivaConExtra (xs : List α) (obs : α → β) (extra : α → γ) : Prop :=
  ∀ x ∈ xs, ∀ y ∈ xs, obs x = obs y → extra x = extra y → x = y

def RecuperaConExtra (xs : List α) (obs : α → β) (extra : α → γ)
    (r : β → γ → Option α) : Prop :=
  ∀ x ∈ xs, r (obs x) (extra x) = some x

theorem recuperador_implica_inyectiva (xs : List α) (obs : α → β) (extra : α → γ)
    (r : β → γ → Option α) (h : RecuperaConExtra xs obs extra r) :
    InyectivaConExtra xs obs extra := by
  intro x hx y hy ho he
  have h1 := h x hx
  have h2 := h y hy
  rw [← ho, ← he, h1] at h2
  exact Option.some.inj h2

private theorem mapa_nodup (xs : List α) (f : α → γ) (hx : xs.Nodup)
    (hi : ∀ x ∈ xs, ∀ y ∈ xs, f x = f y → x = y) : (xs.map f).Nodup := by
  induction xs with
  | nil => simp
  | cons a as ih =>
    have hd := List.nodup_cons.mp hx
    rw [List.map_cons, List.nodup_cons]
    constructor
    · intro hm
      obtain ⟨b, hb, he⟩ := List.mem_map.mp hm
      have eq := hi b (by simp [hb]) a (by simp) he
      exact hd.1 (eq ▸ hb)
    · exact ih hd.2 (fun x hx' y hy' => hi x (by simp [hx']) y (by simp [hy']))

private theorem longitud_le_de_subconjunto [DecidableEq γ] (as bs : List γ)
    (hd : as.Nodup) (hsub : ∀ x ∈ as, x ∈ bs) : as.length ≤ bs.length := by
  induction as generalizing bs with
  | nil => simp
  | cons a as ih =>
    have hn := List.nodup_cons.mp hd
    have ha := hsub a (by simp)
    have ht : ∀ y ∈ as, y ∈ bs.erase a := by
      intro y hy
      have hne : y ≠ a := fun he => hn.1 (he ▸ hy)
      exact (List.mem_erase_of_ne hne).mpr (hsub y (by simp [hy]))
    have hlen := List.length_erase_of_mem ha
    have hpos := List.length_pos_of_mem ha
    have h := ih (bs.erase a) hn.2 ht
    simp only [List.length_cons]
    omega

variable [DecidableEq β]

theorem cota_etiquetas [DecidableEq γ] (xs : List α) (obs : α → β)
    (extra : α → γ) (ks : List γ) (hx : xs.Nodup)
    (hi : InyectivaConExtra xs obs extra) (hc : ∀ x ∈ xs, extra x ∈ ks) (b : β) :
    (fibra xs obs b).length ≤ ks.length := by
  have hnodup : ((fibra xs obs b).map extra).Nodup := by
    apply mapa_nodup _ _ (fibra_nodup xs obs b hx)
    intro x hxm y hym he
    have hm1 := (mem_fibra xs obs b x).mp hxm
    have hm2 := (mem_fibra xs obs b y).mp hym
    exact hi x hm1.1 y hm2.1 (hm1.2.trans hm2.2.symm) he
  have hsub : ∀ e ∈ (fibra xs obs b).map extra, e ∈ ks := by
    intro e he
    obtain ⟨x, hm, rfl⟩ := List.mem_map.mp he
    exact hc x ((mem_fibra xs obs b x).mp hm).1
  simpa using longitud_le_de_subconjunto ((fibra xs obs b).map extra) ks hnodup hsub

/-- Máximo tamaño de una clase. Vale cero en el censo vacío. -/
def maximoFibra (xs : List α) (obs : α → β) : Nat :=
  ((claves xs obs).map (fun b => (fibra xs obs b).length)).max?.getD 0

theorem fibra_le_maximo (xs : List α) (obs : α → β) (b : β) :
    (fibra xs obs b).length ≤ maximoFibra xs obs := by
  by_cases h : b ∈ claves xs obs
  · exact List.le_max?_getD_of_mem (List.mem_map.mpr ⟨b, h, rfl⟩)
  · have hf : fibra xs obs b = [] := by
      apply List.eq_nil_iff_forall_not_mem.mpr
      intro x hm
      have ⟨hx, ho⟩ := (mem_fibra xs obs b x).mp hm
      exact h ((claves_enumera xs obs).2 b |>.mpr ⟨x, hx, ho⟩)
    simp [hf]

theorem maximo_le_iff (xs : List α) (obs : α → β) (n : Nat) :
    maximoFibra xs obs ≤ n ↔ ∀ b, (fibra xs obs b).length ≤ n := by
  constructor
  · intro hm b
    exact Nat.le_trans (fibra_le_maximo xs obs b) hm
  · intro h
    unfold maximoFibra
    cases hm : ((claves xs obs).map (fun b => (fibra xs obs b).length)).max? with
    | none => simp
    | some m =>
      obtain ⟨b, _, he⟩ := List.mem_map.mp (List.max?_mem hm)
      simpa [← he] using h b

theorem maximo_necesario [DecidableEq γ] (xs : List α) (obs : α → β)
    (extra : α → γ) (ks : List γ) (hx : xs.Nodup)
    (hi : InyectivaConExtra xs obs extra) (hc : ∀ x ∈ xs, extra x ∈ ks) :
    maximoFibra xs obs ≤ ks.length :=
  (maximo_le_iff xs obs ks.length).mpr (cota_etiquetas xs obs extra ks hx hi hc)

variable [DecidableEq α]

private theorem indice_devuelve {l : List α} {x : α} (hx : x ∈ l) :
    l[l.idxOf x]? = some x := by
  induction l with
  | nil => simp at hx
  | cons a as ih =>
    by_cases he : a = x
    · subst a
      simp
    · have hm : x ∈ as := by simpa [List.mem_cons, Ne.symm he] using hx
      have hb : (a == x) = false := by simpa using he
      simp only [List.idxOf_cons, hb]
      change as[as.idxOf x]? = some x
      exact ih hm

/-- Posición en la clase ordenada. Solo se usa para las filas censadas. -/
def indice (xs : List α) (obs : α → β) (x : α) : Nat :=
  (fibra xs obs (obs x)).idxOf x

/-- La consulta al censo fijo devuelve none si falta la clave o el índice está fuera de rango. -/
def recuperar (xs : List α) (obs : α → β) (b : β) (i : Nat) : Option α :=
  (fibra xs obs b)[i]?

theorem indice_devuelve_fila (xs : List α) (obs : α → β) (x : α) (hx : x ∈ xs) :
    recuperar xs obs (obs x) (indice xs obs x) = some x :=
  indice_devuelve ((mem_fibra xs obs (obs x) x).mpr ⟨hx, rfl⟩)

theorem indice_inyectivo (xs : List α) (obs : α → β) :
    InyectivaConExtra xs obs (indice xs obs) :=
  recuperador_implica_inyectiva xs obs _ (recuperar xs obs)
    (indice_devuelve_fila xs obs)

theorem indice_lt_fibra (xs : List α) (obs : α → β) (x : α) (hx : x ∈ xs) :
    indice xs obs x < (fibra xs obs (obs x)).length :=
  List.idxOf_lt_length_of_mem ((mem_fibra xs obs (obs x) x).mpr ⟨hx, rfl⟩)

theorem indice_en_alfabeto (xs : List α) (obs : α → β) (n : Nat)
    (hm : maximoFibra xs obs ≤ n) (x : α) (hx : x ∈ xs) :
    indice xs obs x ∈ List.range n := by
  apply List.mem_range.mpr
  have hi := indice_lt_fibra xs obs x hx
  have hf := fibra_le_maximo xs obs (obs x)
  omega

/-- Solo exigimos etiquetas del alfabeto en las filas censadas. Incluye un censo y un alfabeto vacíos. -/
def ReconstruccionCon (xs : List α) (obs : α → β) (n : Nat) : Prop :=
  ∃ extra : α → Nat, ∃ r : β → Nat → Option α,
    (∀ x ∈ xs, extra x ∈ List.range n) ∧ RecuperaConExtra xs obs extra r

theorem alfabeto_suficiente (xs : List α) (obs : α → β) (n : Nat)
    (hm : maximoFibra xs obs ≤ n) : ReconstruccionCon xs obs n :=
  ⟨indice xs obs, recuperar xs obs, indice_en_alfabeto xs obs n hm, indice_devuelve_fila xs obs⟩

omit [DecidableEq α] in
theorem alfabeto_necesario (xs : List α) (obs : α → β) (n : Nat)
    (hx : xs.Nodup) (h : ReconstruccionCon xs obs n) : maximoFibra xs obs ≤ n := by
  obtain ⟨extra, r, hc, hr⟩ := h
  have hi := recuperador_implica_inyectiva xs obs extra r hr
  simpa using maximo_necesario xs obs extra (List.range n) hx hi hc

theorem alfabeto_iff (xs : List α) (obs : α → β) (n : Nat) (hx : xs.Nodup) :
    ReconstruccionCon xs obs n ↔ maximoFibra xs obs ≤ n :=
  ⟨alfabeto_necesario xs obs n hx, alfabeto_suficiente xs obs n⟩

theorem maximo_suficiente (xs : List α) (obs : α → β) :
    ReconstruccionCon xs obs (maximoFibra xs obs) :=
  alfabeto_suficiente xs obs _ (by omega)

/-- Los enteros de 0 a 2^n−1 representan etiquetas de n bits. -/
theorem bits_iff (xs : List α) (obs : α → β) (n : Nat) (hx : xs.Nodup) :
    ReconstruccionCon xs obs (2^n) ↔ maximoFibra xs obs ≤ 2^n :=
  alfabeto_iff xs obs _ hx

omit [DecidableEq α] in
theorem tres_bits_imposibles (xs : List α) (obs : α → β) (hx : xs.Nodup)
    (b : β) (h16 : 16 ≤ (fibra xs obs b).length) :
    ¬ ReconstruccionCon xs obs (2^3) := by
  intro h
  have hm := alfabeto_necesario xs obs (2^3) hx h
  have hf := fibra_le_maximo xs obs b
  omega

theorem cuatro_bits_suficientes (xs : List α) (obs : α → β)
    (h16 : ∀ b, (fibra xs obs b).length ≤ 16) :
    ReconstruccionCon xs obs (2^4) :=
  alfabeto_suficiente xs obs _ ((maximo_le_iff xs obs 16).mpr h16)

def ejemploFilas : List Nat := List.range 16
def ejemploObs (_ : Nat) : Nat := 0

theorem ejemplo_maximo : maximoFibra ejemploFilas ejemploObs = 16 := by decide

theorem ejemplo_imposibilidad :
    ¬ ReconstruccionCon ejemploFilas ejemploObs (2^3) :=
  tres_bits_imposibles ejemploFilas ejemploObs (by decide) 0 (by decide)

theorem ejemplo_suficiencia :
    ReconstruccionCon ejemploFilas ejemploObs (2^4) :=
  alfabeto_suficiente ejemploFilas ejemploObs _ (by decide)

#print axioms recuperador_implica_inyectiva
#print axioms cota_etiquetas
#print axioms fibra_le_maximo
#print axioms maximo_le_iff
#print axioms maximo_necesario
#print axioms indice_devuelve_fila
#print axioms indice_inyectivo
#print axioms indice_lt_fibra
#print axioms indice_en_alfabeto
#print axioms alfabeto_suficiente
#print axioms alfabeto_necesario
#print axioms alfabeto_iff
#print axioms maximo_suficiente
#print axioms bits_iff
#print axioms tres_bits_imposibles
#print axioms cuatro_bits_suficientes
#print axioms ejemplo_maximo
#print axioms ejemplo_imposibilidad
#print axioms ejemplo_suficiencia

end LexLean.Procedencia.Suplemento
