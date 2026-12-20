/- Dos reglas ilustrativas de una asamblea ficticia, sin alcance jurídico.
   Se comprueba la consecuencia de la lectura elegida, incluidos los casos de frontera.
   Un conflicto se informa antes de autorizar el acto. El texto de una regla no entra al kernel. -/
namespace LEXLEAN.Diagnostico

inductive Resultado where
  | permite
  | prohibe
  | conflicto
  | umbralIncumplido
  | indeterminado
  deriving DecidableEq, Repr

/-- R1 permite aprobar con cinco o más votos. R2 prohíbe aprobar durante una suspensión.
    Sin dato de suspensión, si R1 se activa no se puede descartar la objeción de R2.
    Con menos de cinco votos, el umbral ya falla incluso si se ignora la suspensión. -/
def revisar (votos : Option Nat) (suspendida : Option Bool) : Resultado :=
  match votos, suspendida with
  | none, _ => .indeterminado
  | some v, some true => if 5 ≤ v then .conflicto else .prohibe
  | some v, some false => if 5 ≤ v then .permite else .umbralIncumplido
  | some v, none => if 5 ≤ v then .indeterminado else .umbralIncumplido

theorem conflicto_iff (v : Nat) : revisar (some v) (some true) = .conflicto ↔ 5 ≤ v := by
  by_cases h : 5 ≤ v <;> simp [revisar, h]

theorem autorizacion (v : Nat) (h : 5 ≤ v) :
    revisar (some v) (some false) = .permite := by simp [revisar, h]

theorem ninguna_autorizacion_en_suspension (v : Option Nat) :
    revisar v (some true) ≠ .permite := by
  cases v with
  | none => decide
  | some n => by_cases h : 5 ≤ n <;> simp [revisar, h]

theorem falta_dato (v : Nat) (h : 5 ≤ v) :
    revisar (some v) none = .indeterminado := by simp [revisar, h]

theorem unico_borde (v : Nat) : (5 ≤ v ∧ ¬ (5 < v)) ↔ v = 5 := by omega

-- Comparar ambos umbrales en 4 y 6 no detecta el error del traductor.
example : (5 ≤ (4:Nat) ↔ 5 < 4) ∧ (5 ≤ (6:Nat) ↔ 5 < 6) := by decide
example : ¬ (5 ≤ (5:Nat) ↔ 5 < 5) := by decide

#print axioms conflicto_iff
#print axioms ninguna_autorizacion_en_suspension
#print axioms unico_borde

end LEXLEAN.Diagnostico
