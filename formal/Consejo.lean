import Std

/-!
  P4.3 · modelo experimental del Consejo de ocho miembros.
  La presidencia está presente. Los otros siete se cuentan en a (sí),
  n (no), e (ausentes), con a + n + e = 7. No hay abstenciones.
-/
namespace ConsejoP4

set_option autoImplicit false

inductive Convocatoria where
  | primera
  | segunda
  deriving DecidableEq, Repr

def valido (a n e : Nat) : Prop := a + n + e = 7
def presentes (a n : Nat) : Nat := a + n + 1
def favorables (pres : Bool) (a : Nat) : Nat := a + (if pres then 1 else 0)
def negativos (pres : Bool) (n : Nat) : Nat := n + (if pres then 0 else 1)

def quorum (c : Convocatoria) (a n : Nat) : Prop :=
  match c with
  | .primera => presentes a n = 8
  | .segunda => 6 ≤ presentes a n

def umbral (c : Convocatoria) (pres : Bool) (a n : Nat) : Prop :=
  quorum c a n ∧ 5 ≤ favorables pres a

def amplio (c : Convocatoria) (pres : Bool) (a n : Nat) : Prop :=
  quorum c a n ∧
    (5 ≤ favorables pres a ∨ (pres = true ∧ favorables pres a = negativos pres n))

def restringido (c : Convocatoria) (pres : Bool) (a n : Nat) : Prop :=
  quorum c a n ∧ (5 ≤ favorables pres a ∨
    (pres = true ∧ favorables pres a = negativos pres n ∧ presentes a n = 8))

/-- El umbral ordinario es una condición suficiente para las otras dos lecturas. -/
theorem umbral_implica_restringido (c : Convocatoria) (pres : Bool) (a n : Nat) :
    umbral c pres a n → restringido c pres a n := by
  intro h
  exact ⟨h.1, Or.inl h.2⟩

theorem restringido_implica_amplio (c : Convocatoria) (pres : Bool) (a n : Nat) :
    restringido c pres a n → amplio c pres a n := by
  intro h
  rcases h with ⟨hq, h5 | ⟨hp, he, _⟩⟩
  · exact ⟨hq, Or.inl h5⟩
  · exact ⟨hq, Or.inr ⟨hp, he⟩⟩

/-- Caracterización global en el dominio de P4.3, no mera comprobación de 210 filas. -/
theorem diferencia_amplio_restringido
    (c : Convocatoria) (pres : Bool) (a n e : Nat) (h : valido a n e) :
    (amplio c pres a n ∧ ¬ restringido c pres a n) ↔
      (c = .segunda ∧ pres = true ∧ a = 2 ∧ n = 3 ∧ e = 2) := by
  cases c <;> cases pres <;>
    simp [valido, amplio, restringido, quorum, presentes, favorables, negativos] at * <;>
    omega

theorem diferencia_restringido_umbral
    (c : Convocatoria) (pres : Bool) (a n e : Nat) (h : valido a n e) :
    (restringido c pres a n ∧ ¬ umbral c pres a n) ↔
      (pres = true ∧ a = 3 ∧ n = 4 ∧ e = 0) := by
  cases c <;> cases pres <;>
    simp [valido, restringido, umbral, quorum, presentes, favorables, negativos] at * <;>
    omega

theorem diferencia_amplio_umbral
    (c : Convocatoria) (pres : Bool) (a n e : Nat) (h : valido a n e) :
    (amplio c pres a n ∧ ¬ umbral c pres a n) ↔
      (pres = true ∧ ((a = 3 ∧ n = 4 ∧ e = 0) ∨
        (c = .segunda ∧ a = 2 ∧ n = 3 ∧ e = 2))) := by
  cases c <;> cases pres <;>
    simp [valido, amplio, umbral, quorum, presentes, favorables, negativos] at * <;>
    omega

/-- Invertir sólo el voto de la presidencia modifica el total favorable. -/
theorem inversion_presidencial (a : Nat) :
    favorables true a = favorables false a + 1 := by
  simp [favorables]

/-- El intercambio con un opositor presente conserva los tres totales. -/
theorem intercambio_conserva_totales (a n : Nat) (hn : 0 < n) :
    presentes a n = presentes (a + 1) (n - 1) ∧
    favorables true a = favorables false (a + 1) ∧
    negativos true n = negativos false (n - 1) := by
  simp [presentes, favorables, negativos]
  omega

/-- En cualquiera de los casos discrepantes, el intercambio elimina el desempate favorable. -/
theorem intercambio_suprime_discrepancia (a n e : Nat) (h : valido a n e)
    (hd : amplio .segunda true a n ∧ ¬ restringido .segunda true a n) :
    ¬ amplio .segunda false (a + 1) (n - 1) ∧
      ¬ restringido .segunda false (a + 1) (n - 1) := by
  have caracterizada := (diferencia_amplio_restringido .segunda true a n e h).mp hd
  rcases caracterizada with ⟨_, _, ha, hn, _⟩
  simp [ha, hn, amplio, restringido, quorum, presentes, favorables, negativos]

/-- Testigo suficiente para refutar equivalencia y control de la mínima variación. -/
theorem testigo : amplio .segunda true 2 3 ∧ ¬ restringido .segunda true 2 3 := by
  simp [amplio, restringido, quorum, presentes, favorables, negativos]

theorem testigo_intercambiado :
    ¬ amplio .segunda false 3 2 ∧ ¬ restringido .segunda false 3 2 := by
  simp [amplio, restringido, quorum, presentes, favorables, negativos]

theorem testigo_sin_quorum :
    5 ≤ favorables true 4 ∧ ¬ umbral .primera true 4 0 := by
  simp [umbral, quorum, presentes, favorables]

theorem no_equivalencia : ¬ (∀ c pres a n, amplio c pres a n ↔ restringido c pres a n) := by
  intro h
  exact testigo.2 ((h .segunda true 2 3).mp testigo.1)

#print axioms umbral_implica_restringido
#print axioms restringido_implica_amplio
#print axioms diferencia_amplio_restringido
#print axioms diferencia_restringido_umbral
#print axioms diferencia_amplio_umbral
#print axioms inversion_presidencial
#print axioms intercambio_conserva_totales
#print axioms intercambio_suprime_discrepancia
#print axioms testigo
#print axioms testigo_intercambiado
#print axioms testigo_sin_quorum
#print axioms no_equivalencia

end ConsejoP4
