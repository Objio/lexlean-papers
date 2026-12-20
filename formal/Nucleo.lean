/- Condición mínima de coherencia para una misma clave.
   Los soportes ya fueron admitidos fuera de este modelo. El núcleo conserva un conflicto
   en lugar de escoger un lado. Esta política no prueba la suficiencia de la evidencia. -/
namespace LexLean.Nucleo

structure Clave where
  jurisdiccion : String
  version : String
  acto : String
  sujeto : String
  momento : String
  proposicion : String
  deriving DecidableEq, Repr

structure Soporte where
  clave : Clave
  aFavor : Bool
  deriving Repr

inductive Estado where
  | sinDato | afirmada | negada | conflicto
  deriving DecidableEq, Repr

def consta (k : Clave) (xs : List Soporte) (b : Bool) : Bool :=
  xs.any fun s => decide (s.clave = k) && s.aFavor == b

def decidir (k : Clave) (xs : List Soporte) : Estado :=
  match consta k xs true, consta k xs false with
  | false, false => .sinDato
  | true, false => .afirmada
  | false, true => .negada
  | true, true => .conflicto

/-- Certificación interna de una posición sobre una clave, sin fuerza legal. -/
def certifica (k : Clave) (xs : List Soporte) (b : Bool) : Prop :=
  consta k xs b = true ∧ consta k xs (!b) = false

theorem noDoble (k : Clave) (xs : List Soporte) :
    ¬ (certifica k xs true ∧ certifica k xs false) := by
  intro h
  have contra : consta k xs false = false := h.1.2
  have favor : consta k xs false = true := h.2.1
  simp [contra] at favor

theorem bloquearConflicto (k : Clave) (xs : List Soporte) (h : decidir k xs = .conflicto)
    (b : Bool) : ¬ certifica k xs b := by
  cases hp : consta k xs true <;> cases hn : consta k xs false <;> cases b <;>
    simp [decidir, certifica, hp, hn] at *

theorem bloquearAusencia (k : Clave) (xs : List Soporte) (h : decidir k xs = .sinDato)
    (b : Bool) : ¬ certifica k xs b := by
  cases hp : consta k xs true <;> cases hn : consta k xs false <;> cases b <;>
    simp [decidir, certifica, hp, hn] at *

theorem ajeno (k : Clave) (xs : List Soporte) (s : Soporte) (h : s.clave ≠ k) :
    decidir k (s :: xs) = decidir k xs := by
  simp [decidir, consta, h]

theorem mismoSoporte (k : Clave) (xs : List Soporte) (s : Soporte) :
    decidir k (s :: s :: xs) = decidir k (s :: xs) := by
  simp [decidir, consta]

/-- El estado y la certificación coinciden en ambos sentidos, incluso para la negación. -/
theorem exactitud (k : Clave) (xs : List Soporte) (b : Bool) :
    certifica k xs b ↔ decidir k xs = (if b then .afirmada else .negada) := by
  cases hp : consta k xs true <;> cases hn : consta k xs false <;> cases b <;>
    simp [decidir, certifica, hp, hn]

theorem intercambio (k : Clave) (xs : List Soporte) (s t : Soporte) :
    decidir k (s :: t :: xs) = decidir k (t :: s :: xs) := by
  have cambia (a b c : Bool) : (a || (b || c)) = (b || (a || c)) := by
    cases a <;> cases b <;> rfl
  simp only [decidir, consta, List.any_cons]
  rw [cambia, cambia (decide (s.clave = k) && (s.aFavor == false))]

end LexLean.Nucleo
