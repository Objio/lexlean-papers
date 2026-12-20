-- Modelo de revisión de condiciones. Ningún constructor representa un fallo judicial.
namespace Lexlean.ReviewIR

inductive Tri where
  | yes | no | unknown
  deriving DecidableEq, Repr

def inverse : Tri → Tri
  | .yes => .no
  | .no => .yes
  | .unknown => .unknown

def meet : Tri → Tri → Tri
  | .no, _ => .no
  | _, .no => .no
  | .yes, .yes => .yes
  | _, _ => .unknown

def join : Tri → Tri → Tri
  | .yes, _ => .yes
  | _, .yes => .yes
  | .no, .no => .no
  | _, _ => .unknown

inductive Expr where
  | atom (i : Nat)
  | neg (e : Expr)
  | both (left right : Expr)
  | either (left right : Expr)

def denote (f : Nat → Tri) : Expr → Tri
  | .atom i => f i
  | .neg x => inverse (denote f x)
  | .both x y => meet (denote f x) (denote f y)
  | .either x y => join (denote f x) (denote f y)

inductive Op where
  | read (i : Nat)
  | flip
  | conj
  | disj

-- La continuación se ejecuta después del árbol. El compilador no recibe hechos.
def emit : Expr → List Op → List Op
  | .atom i, k => .read i :: k
  | .neg e, k => emit e (.flip :: k)
  | .both x y, k => emit x (emit y (.conj :: k))
  | .either x y, k => emit x (emit y (.disj :: k))

def execute (f : Nat → Tri) : List Op → List Tri → Option (List Tri)
  | [], s => some s
  | .read i :: k, s => execute f k (f i :: s)
  | .flip :: k, v :: s => execute f k (inverse v :: s)
  | .conj :: k, y :: x :: s => execute f k (meet x y :: s)
  | .disj :: k, y :: x :: s => execute f k (join x y :: s)
  | _, _ => none

def machine (f : Nat → Tri) (e : Expr) : Option Tri :=
  match execute f (emit e []) [] with
  | some [v] => some v
  | _ => none

-- La pila inicial y la continuación son arbitrarias, incluso si la continuación falla.
theorem stackLaw (e : Expr) (f : Nat → Tri) (s : List Tri) (k : List Op) :
    execute f (emit e k) s = execute f k (denote f e :: s) := by
  induction e generalizing s k with
  | atom i => rfl
  | neg e ih => simp only [emit, ih, execute, denote]
  | both x y ihx ihy => simp only [emit, ihx, ihy, execute, denote]
  | either x y ihx ihy => simp only [emit, ihx, ihy, execute, denote]

theorem preserve (e : Expr) (f : Nat → Tri) : machine f e = some (denote f e) := by
  unfold machine
  rw [stackLaw]
  rfl

-- Todas las guardas externas se suponen enumeradas por una política revisada.
-- La prueba no establece que esa política cubra todas las normas relevantes.
def ready (g : List Tri) (out : Option Tri) : Prop :=
  (∀ v ∈ g, v = Tri.yes) ∧ out = some Tri.yes

theorem readyIff (e : Expr) (f : Nat → Tri) (g : List Tri) :
    ready g (machine f e) ↔ (∀ v ∈ g, v = Tri.yes) ∧ denote f e = Tri.yes := by
  simp [ready, preserve]

theorem pendingGuard (g : List Tri) (x : Option Tri) (h : Tri.unknown ∈ g) :
    ¬ ready g x := by
  intro a
  have impossible := a.1 Tri.unknown h
  cases impossible

theorem exceptionGate (e ex : Expr) (f : Nat → Tri) (g : List Tri)
    (h : denote f ex ≠ Tri.no) : ¬ ready g (machine f (.both e (.neg ex))) := by
  intro a
  have p := ((readyIff _ _ _).mp a).2
  simp only [denote] at p
  cases he : denote f ex <;> cases hv : denote f e <;>
    simp [he, hv, inverse, meet] at h p

theorem pendingTerm (e : Expr) (f : Nat → Tri) (g : List Tri)
    (h : denote f e = Tri.unknown) : ¬ ready g (machine f e) := by
  intro a
  have p := ((readyIff _ _ _).mp a).2
  rw [h] at p
  cases p

-- La información crece si se rellenan huecos sin contradecir un dato previo.
def refines (a b : Tri) : Prop := a = Tri.unknown ∨ a = b

private theorem invRef (a b : Tri) (h : refines a b) :
    refines (inverse a) (inverse b) := by
  cases a <;> cases b <;> simp_all [refines, inverse]

private theorem meetRef (a b c d : Tri) (h : refines a b) (i : refines c d) :
    refines (meet a c) (meet b d) := by
  cases a <;> cases b <;> cases c <;> cases d <;> simp_all [refines, meet]

private theorem joinRef (a b c d : Tri) (h : refines a b) (i : refines c d) :
    refines (join a c) (join b d) := by
  cases a <;> cases b <;> cases c <;> cases d <;> simp_all [refines, join]

theorem informationLaw (e : Expr) (f f' : Nat → Tri)
    (h : ∀ i, refines (f i) (f' i)) : refines (denote f e) (denote f' e) := by
  induction e with
  | atom i => exact h i
  | neg _ ih => exact invRef _ _ ih
  | both _ _ hx hy => exact meetRef _ _ _ _ hx hy
  | either _ _ hx hy => exact joinRef _ _ _ _ hx hy

-- Política de este experimento. No afirma que el Derecho se agote en seis controles.
inductive Gate where
  | binaryIdentity | folioSequence | temporalReview | applicability
  | independentInterpretation | instanceCertificate
  deriving DecidableEq, Repr

def eligible (g : Gate → Tri) (out : Option Tri) : Prop :=
  (∀ i : Gate, g i = .yes) ∧ out = some .yes

theorem missingGate (e : Expr) (f : Nat → Tri) (g : Gate → Tri) (which : Gate)
    (h : g which ≠ .yes) : ¬ eligible g (machine f e) := by
  intro decision
  exact h (decision.1 which)

theorem unboundClosed (e : Expr) (f : Nat → Tri) :
    ¬ eligible (fun _ => .unknown) (machine f e) := by
  exact missingGate e f (fun _ => .unknown) .binaryIdentity (by decide)

-- Un resultado ya determinado se conserva al completar premisas sin contradecirlas.
theorem stableValue (e : Expr) (f f' : Nat → Tri) (v : Tri)
    (h : ∀ i, refines (f i) (f' i)) (k : machine f e = some v) (d : v ≠ .unknown) :
    machine f' e = some v := by
  rw [preserve] at k
  have hv : denote f e = v := Option.some.inj k
  have hi := informationLaw e f f' h
  rw [hv] at hi
  rw [preserve, (hi.resolve_left d).symm]

-- Un hecho y su negación comparten identidad. Kleene conserva una duda que
-- desaparecería bajo cualquiera de las dos completaciones binarias del hecho.
theorem correlationGap (i : Nat) :
    machine (fun _ => .unknown) (.either (.atom i) (.neg (.atom i))) = some .unknown ∧
    ∀ f : Nat → Tri, f i ≠ .unknown →
      machine f (.either (.atom i) (.neg (.atom i))) = some .yes := by
  constructor
  · rw [preserve]
    rfl
  · intro f h
    rw [preserve]
    simp only [denote]
    cases hx : f i <;> simp [hx, inverse, join] at h ⊢

end Lexlean.ReviewIR
