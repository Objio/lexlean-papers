import Activacion

/- Instancia binaria de la confrontación. Las dos reglas ya fueron revisadas.
   Todos los hechos tienen valor y ambas reglas se refieren a la misma clave.
   La primera permite la acción y la segunda la prohíbe. -/
namespace LexLean.Identificacion
open LexLean.Nucleo LexLean.Activacion

def habilitada (b : Bool) : Aplicacion :=
  if b then .activa else .descartada

def paso (permiso prohibicion : Bool) (orden : Prioridad) : Estado :=
  resolver (habilitada permiso) (habilitada prohibicion) orden

/-- Dos lecturas comparadas en la misma fila. Si prevalece la prohibición,
    la salida muestra el permiso únicamente fuera de la región prohibida. -/
theorem igualConPrioridad (a b c d : Bool) :
    paso a b .segunda = paso c d .segunda ↔
    (b = d ∧ (b = false → a = c)) := by
  cases a <;> cases b <;> cases c <;> cases d <;> decide

/-- Es imprescindible observar por separado el conflicto y la ausencia de efecto. -/
theorem sinPrioridad (a b c d : Bool) :
    paso a b .ninguna = paso c d .ninguna ↔ a = c ∧ b = d := by
  cases a <;> cases b <;> cases c <;> cases d <;> decide

/-- Dos preferencias hipotéticas opuestas también permiten distinguir los pares.
    No se afirma que un operador esté autorizado a cambiar el orden jurídico. -/
theorem reconstruirConDobleLectura (a b c d : Bool) :
    (paso a b .segunda = paso c d .segunda ∧ paso a b .primera = paso c d .primera) ↔
    a = c ∧ b = d := by
  cases a <;> cases b <;> cases c <;> cases d <;> decide

/-- Un mínimo incluye un testigo y una cota. Si el destino no se alcanza,
    ningún número satisface el predicado. -/
def esMinimo {X D : Type} (f : X → Estado) (cambiar : X → D → X)
    (coste : D → Nat) (x : X) (destino : Estado) (k : Nat) : Prop :=
  (∃ δ, f (cambiar x δ) = destino ∧ coste δ = k) ∧
  (∀ δ, f (cambiar x δ) = destino → k ≤ coste δ)

/-- Mismo espacio de intervenciones y mismo coste. No se exige que todo
    resultado sea alcanzable. El tipo D puede estar vacío. -/
theorem mismaDistancia {X D : Type} (f g : X → Estado) (igual : ∀ x, f x = g x)
    (cambiar : X → D → X) (coste : D → Nat) (x : X) (destino : Estado) (k : Nat) :
    esMinimo f cambiar coste x destino k ↔ esMinimo g cambiar coste x destino k := by
  constructor
  · intro h
    obtain ⟨⟨δ, lograda, valor⟩, cota⟩ := h
    exact ⟨⟨δ, (igual _).symm.trans lograda, valor⟩,
      fun d alcanza => cota d ((igual _).trans alcanza)⟩
  · intro h
    obtain ⟨⟨δ, lograda, valor⟩, cota⟩ := h
    exact ⟨⟨δ, (igual _).trans lograda, valor⟩,
      fun d alcanza => cota d ((igual _).symm.trans alcanza)⟩

def permisoUno (a _x : Bool) : Bool := a
def permisoDos (a x : Bool) : Bool := a && x
def bloqueo (a x : Bool) : Bool := a && !x

def uno (a x : Bool) (p : Prioridad) : Estado := paso (permisoUno a x) (bloqueo a x) p
def dos (a x : Bool) (p : Prioridad) : Estado := paso (permisoDos a x) (bloqueo a x) p

theorem siempreIguales (a x : Bool) : uno a x .segunda = dos a x .segunda := by
  cases a <;> cases x <;> decide

theorem distintoFundamento :
    permisoUno true false ≠ permisoDos true false ∧
    uno true false .segunda = .negada ∧ dos true false .segunda = .negada := by
  decide

theorem unaFilaDistinta (a x : Bool) :
    permisoUno a x ≠ permisoDos a x ↔ (a = true ∧ x = false) := by
  cases a <;> cases x <;> decide

theorem retirarPreferencia (a x : Bool) :
    uno a x .ninguna ≠ dos a x .ninguna ↔ (a = true ∧ x = false) := by
  cases a <;> cases x <;> decide

end LexLean.Identificacion
