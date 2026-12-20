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

/-- Referencia documental suministrada por la capa de evidencia, sin juicio de autenticidad. -/
structure Origen where
  documento : String
  pagina : Nat
  localizador : String
  deriving Repr

structure Pieza where
  soporte : Soporte
  origen : Origen
  deriving Repr

structure Traza where
  estado : Estado
  aFavor : List Pieza
  enContra : List Pieza
  deriving Repr

def referencias (k : Clave) (xs : List Pieza) (b : Bool) : List Pieza :=
  xs.filter fun p => decide (p.soporte.clave = k) && p.soporte.aFavor == b

def rastrear (k : Clave) (xs : List Pieza) : Traza :=
  ⟨decidir k (xs.map Pieza.soporte), referencias k xs true, referencias k xs false⟩

theorem exactitudTraza (k : Clave) (xs : List Pieza) (b : Bool) (p : Pieza) :
    p ∈ referencias k xs b ↔ p ∈ xs ∧ p.soporte.clave = k ∧ p.soporte.aFavor = b := by
  simp [referencias]

theorem trazaSoporte (k : Clave) (xs : List Pieza) (b : Bool) :
    consta k (xs.map Pieza.soporte) b = true ↔ ∃ p, p ∈ referencias k xs b := by
  simp [consta, referencias, List.any_eq_true]

theorem conflictoConRastros (k : Clave) (xs : List Pieza) :
    (rastrear k xs).estado = .conflicto ↔
      (∃ p, p ∈ (rastrear k xs).aFavor) ∧ (∃ p, p ∈ (rastrear k xs).enContra) := by
  change decidir k (xs.map Pieza.soporte) = .conflicto ↔
    (∃ p, p ∈ referencias k xs true) ∧ (∃ p, p ∈ referencias k xs false)
  rw [← trazaSoporte, ← trazaSoporte]
  unfold decidir
  cases consta k (xs.map Pieza.soporte) true <;>
    cases consta k (xs.map Pieza.soporte) false <;> decide

end LexLean.Nucleo


/- Se estudia un par de lecturas opuestas de la misma proposición y clave.
   La validez del ámbito y del vínculo de prioridad se valora fuera del núcleo. -/
namespace LexLean.Activacion
open LexLean.Nucleo

structure Condiciones where
  competencia : Estado
  vigencia : Estado
  alcance : Estado
  supuesto : Estado
  excepcion : Estado
  deriving DecidableEq, Repr

inductive Aplicacion where
  | activa | descartada | pendiente | conflicto
  deriving DecidableEq, Repr

def objetivo : Condiciones := ⟨.afirmada, .afirmada, .afirmada, .afirmada, .negada⟩

def activar (c : Condiciones) : Aplicacion :=
  if c = objetivo then .activa
  else if [c.competencia,c.vigencia,c.alcance,c.supuesto,c.excepcion].contains .conflicto
    then .conflicto
  else if [c.competencia,c.vigencia,c.alcance,c.supuesto].contains .negada ||
          c.excepcion == .afirmada then .descartada
  else .pendiente

theorem activacionExacta (c : Condiciones) :
    activar c = .activa ↔ c = objetivo := by
  unfold activar
  split <;> simp_all
  split <;> simp_all
  split <;> simp_all

private def costo (a b : Estado) : Nat := if a = b then 0 else 1

private theorem costoCero (a b : Estado) : costo a b = 0 ↔ a = b := by
  unfold costo
  split <;> simp_all

def distancia (a b : Condiciones) : Nat :=
  costo a.competencia b.competencia +
  costo a.vigencia b.vigencia +
  costo a.alcance b.alcance +
  costo a.supuesto b.supuesto +
  costo a.excepcion b.excepcion

/-- Toda configuración activadora difiere en esas mismas coordenadas.
    Aquí cada coordenada cuesta uno. No afirmamos que pueda modificarse en un expediente. -/
theorem cambiosNecesarios (inicial otra : Condiciones) (h : activar otra = .activa) :
    distancia inicial otra = distancia inicial objetivo := by
  rw [(activacionExacta otra).mp h]

theorem ceroSiActiva (c : Condiciones) :
    distancia c objetivo = 0 ↔ activar c = .activa := by
  rw [activacionExacta]
  rcases c with ⟨a,b,d,e,f⟩
  simp [distancia, objetivo, costoCero, and_assoc]

inductive Prioridad where
  | primera | segunda | ninguna | ciclo
  deriving DecidableEq, Repr

/-- Cada entrada ya incluye identidad, alcance, habilitación y fundamento de un vínculo.
    Se exige despejar también la relación inversa. -/
def prelacion (directa inversa : Estado) : Prioridad :=
  match directa, inversa with
  | .afirmada, .negada => .primera
  | .negada, .afirmada => .segunda
  | .afirmada, .afirmada => .ciclo
  | _, _ => .ninguna

/-- La primera lectura sostiene la proposición y la segunda su negación.
    Ante oposición pendiente se suspende la salida. La preferencia solo se usa si ambas se activan. -/
def resolver (a b : Aplicacion) (p : Prioridad) : Estado :=
  let choque := match p with
    | .primera => Estado.afirmada
    | .segunda => .negada
    | .ninguna => .conflicto
    | .ciclo => .conflicto
  match a with
  | .conflicto => .conflicto
  | .pendiente =>
    match b with
    | .activa => .sinDato
    | .descartada => .sinDato
    | .pendiente => .sinDato
    | .conflicto => .conflicto
  | .descartada =>
    match b with
    | .activa => .negada
    | .descartada => .sinDato
    | .pendiente => .sinDato
    | .conflicto => .conflicto
  | .activa =>
    match b with
    | .activa => choque
    | .descartada => .afirmada
    | .pendiente => .sinDato
    | .conflicto => .conflicto

theorem sinPrelacion (p : Prioridad) :
    resolver .activa .activa p = .conflicto ↔ (p = .ninguna ∨ p = .ciclo) := by
  cases p <;> decide

theorem vinculoInsuficiente (a b : Estado) :
    prelacion a b = .primera ↔ (a = .afirmada ∧ b = .negada) := by
  cases a <;> cases b <;> decide

theorem ganaSoloActiva (a b : Aplicacion) (p : Prioridad)
    (h : resolver a b p = .afirmada) : a = .activa := by
  cases a <;> cases b <;> cases p <;> simp [resolver] at *

theorem pierdeSoloActiva (a b : Aplicacion) (p : Prioridad)
    (h : resolver a b p = .negada) : b = .activa := by
  cases a <;> cases b <;> cases p <;> simp [resolver] at *

def invertir : Estado → Estado
  | .afirmada => .negada
  | .negada => .afirmada
  | x => x

def reverso : Prioridad → Prioridad
  | .primera => .segunda
  | .segunda => .primera
  | p => p

theorem intercambiar (a b : Aplicacion) (p : Prioridad) :
    resolver b a (reverso p) = invertir (resolver a b p) := by
  cases a <;> cases b <;> cases p <;> rfl

theorem oposicionPendiente (p : Prioridad) :
    resolver .activa .pendiente p = .sinDato ∧ resolver .pendiente .activa p = .sinDato := by
  exact ⟨rfl,rfl⟩

structure Regla where
  id : String
  clave : Clave
  aFavor : Bool
  condiciones : Condiciones
  deriving Repr

structure Vinculo where
  primera : String
  segunda : String
  clave : Clave
  fundamento : Origen
  condiciones : Condiciones
  directa : Estado
  inversa : Estado
  deriving Repr

/-- Ninguna coincidencia parcial habilita la comparación de dos lecturas. -/
def mismoAsunto (a b : Regla) : Bool :=
  decide (a.clave = b.clave ∧ a.id ≠ b.id ∧ a.id ≠ "" ∧ b.id ≠ "" ∧
    a.aFavor = true ∧ b.aFavor = false)

/-- Se exige que el vínculo identifique precisamente el par, su clave y una referencia.
    La presencia de una referencia no demuestra que esa fuente exista o tenga autoridad. -/
def corresponde (a b : Regla) (v : Vinculo) : Bool :=
  mismoAsunto a b && decide (v.primera = a.id ∧ v.segunda = b.id ∧ v.clave = a.clave ∧
    v.fundamento.documento ≠ "" ∧ 0 < v.fundamento.pagina ∧
    v.fundamento.localizador ≠ "" ∧ activar v.condiciones = .activa)

def preferencia (a b : Regla) (v : Vinculo) : Prioridad :=
  if corresponde a b v then prelacion v.directa v.inversa else .ninguna

/-- Esta es la entrada para confrontar lecturas identificadas. Un par ajeno devuelve none. -/
def confrontar (a b : Regla) (v : Vinculo) : Option Estado :=
  if mismoAsunto a b then
    some (resolver (activar a.condiciones) (activar b.condiciones) (preferencia a b v))
  else none

theorem soloMismaClave (a b : Regla) (v : Vinculo) (h : a.clave ≠ b.clave) :
    confrontar a b v = none := by
  simp [confrontar, mismoAsunto, h]

theorem prioridadVinculada (a b : Regla) (v : Vinculo)
    (h : preferencia a b v = .primera) :
    v.primera = a.id ∧ v.segunda = b.id ∧ v.clave = a.clave ∧
    activar v.condiciones = .activa ∧ v.directa = .afirmada ∧ v.inversa = .negada := by
  unfold preferencia at h
  split at h
  · rename_i hc
    have dir := (vinculoInsuficiente _ _).mp h
    simp [corresponde] at hc
    exact ⟨hc.2.1, hc.2.2.1, hc.2.2.2.1, hc.2.2.2.2.2.2.2, dir⟩
  · contradiction

theorem faltaVinculo (a b : Regla) (v : Vinculo) (h : corresponde a b v = false) :
    preferencia a b v = .ninguna := by
  simp [preferencia, h]

theorem conflictoSinPreferencia (a b : Regla) (v : Vinculo) (hc : mismoAsunto a b = true)
    (ha : activar a.condiciones = .activa) (hb : activar b.condiciones = .activa)
    (hv : corresponde a b v = false) :
    confrontar a b v = some .conflicto := by
  simp [confrontar, hc, ha, hb, faltaVinculo a b v hv, resolver]

end LexLean.Activacion

/- Huella SHA-256 de la solicitud canónica: bc32a22f559c66859ffac0994f493de8c19c100fe4fdb5b9f8cd31efb317d7b5
   R1 permite, R2 prohíbe. Cada bit verdadero invierte una valoración.
   Jurisdicción, marco común, acto, sujeto, momento y proposición se sustituyen por símbolos.
   El examen de fuentes, revisiones y hechos queda fuera de la demostración. -/
namespace LexLean.Instancia
open LexLean.Nucleo LexLean.Activacion
set_option maxHeartbeats 4000000
set_option maxRecDepth 3000

def clave : Clave := ⟨"J", "V", "A", "S", "M", "P"⟩
def vinculo : Vinculo := ⟨"R1", "R2", clave, ⟨"D", 1, "L"⟩, objetivo, .negada, .afirmada⟩
def valorar (x : Bool) : Estado := if x then .afirmada else .negada

def reglasDelCaso (b1 b2 : Bool) : Regla × Regla :=
  let h1 : Bool := !b1
  let h2 : Bool := b2
  let r1 : Regla := ⟨"R1", clave, true,
    ⟨.afirmada, .afirmada, .afirmada, (valorar (h1)), (valorar (false))⟩⟩
  let r2 : Regla := ⟨"R2", clave, false,
    ⟨.afirmada, .afirmada, .afirmada, (valorar (h1)), (valorar (h2))⟩⟩
  (r1,r2)

def activas (b1 b2 : Bool) : Bool × Bool :=
  let par := reglasDelCaso b1 b2
  (decide (activar par.fst.condiciones = .activa), decide (activar par.snd.condiciones = .activa))

def prioridad (b1 b2 : Bool) : Prioridad :=
  let par := reglasDelCaso b1 b2
  preferencia par.fst par.snd vinculo

def resultado (b1 b2 : Bool) : Option Estado :=
  let par := reglasDelCaso b1 b2
  confrontar par.fst par.snd vinculo

def costo (b1 b2 : Bool) : Nat := (if b1 then 1 else 0) + (if b2 then 1 else 0)
def efecto : Option Estado → Nat
  | some .afirmada => 1
  | some .negada => 2
  | _ => 0

-- Tabla calculada por el evaluador de expedientes.
def esperadas (b1 b2 : Bool) : Bool × Bool :=
  (if b1 then (if b2 then (false, false) else (false, false)) else (if b2 then (true, false) else (true, true)))

def esperado (b1 b2 : Bool) : Option Estado :=
  (if b1 then (if b2 then some .sinDato else some .sinDato) else (if b2 then some .afirmada else some .negada))

def minimoPorEstado : Estado → Option Nat
  | .afirmada => some 1
  | .negada => some 0
  | .sinDato => some 1
  | .conflicto => none

def alcanzaCota : Option Nat → Nat → Bool
  | some k, n => decide (k ≤ n)
  | none, _ => false

theorem resultadoInicial :
    resultado false false = some .negada := by
  decide

theorem tablaActivacion (b1 b2 : Bool) :
    activas b1 b2 = esperadas b1 b2 := by
  cases b1 <;> cases b2 <;> decide

theorem prioridadDelPar (b1 b2 : Bool) :
    prioridad b1 b2 = .segunda := by
  cases b1 <;> cases b2 <;> decide

theorem tablaCompleta (b1 b2 : Bool) :
    resultado b1 b2 = esperado b1 b2 := by
  cases b1 <;> cases b2 <;> decide

theorem cota (b1 b2 : Bool) :
    efecto (resultado b1 b2) ≠ efecto (some .negada) → 1 ≤ costo b1 b2 := by
  rw [tablaCompleta]
  cases b1 <;> cases b2 <;> decide

theorem todosLosMinimos (b1 b2 : Bool) :
    (efecto (resultado b1 b2) ≠ efecto (some .negada) ∧ costo b1 b2 ≤ 1) ↔
    ((b1 = true ∧ b2 = false) ∨ (b1 = false ∧ b2 = true)) := by
  rw [tablaCompleta]
  cases b1 <;> cases b2 <;> decide

theorem testigo :
    efecto (resultado true false) ≠ efecto (some .negada) ∧ costo true false = 1 := by
  rw [tablaCompleta]
  decide

theorem cotaPorObjetivo (b1 b2 : Bool) :
    alcanzaCota (minimoPorEstado ((resultado b1 b2).getD .sinDato)) (costo b1 b2) = true := by
  rw [tablaCompleta]
  cases b1 <;> cases b2 <;> decide

theorem fronteraExacta (b1 b2 : Bool) :
    (minimoPorEstado ((resultado b1 b2).getD .sinDato) = some (costo b1 b2)) ↔
    ((b1 = false ∧ b2 = true) ∨ (b1 = false ∧ b2 = false) ∨ (b1 = true ∧ b2 = false)) := by
  rw [tablaCompleta]
  cases b1 <;> cases b2 <;> decide

theorem objetivosImposibles (e : Estado) :
    minimoPorEstado e = none ↔
    (resultado false false ≠ some e ∧
     resultado true false ≠ some e ∧
     resultado false true ≠ some e ∧
     resultado true true ≠ some e) := by
  simp only [tablaCompleta]
  cases e <;> decide

theorem alcanza_afirmada :
    resultado false true = some .afirmada ∧ minimoPorEstado .afirmada = some (costo false true) := by
  rw [tablaCompleta]
  decide

theorem alcanza_negada :
    resultado false false = some .negada ∧ minimoPorEstado .negada = some (costo false false) := by
  rw [tablaCompleta]
  decide

theorem alcanza_sinDato :
    resultado true false = some .sinDato ∧ minimoPorEstado .sinDato = some (costo true false) := by
  rw [tablaCompleta]
  decide

#print axioms resultadoInicial
#print axioms tablaActivacion
#print axioms prioridadDelPar
#print axioms tablaCompleta
#print axioms cota
#print axioms todosLosMinimos
#print axioms testigo
#print axioms cotaPorObjetivo
#print axioms fronteraExacta
#print axioms objetivosImposibles
#print axioms alcanza_afirmada
#print axioms alcanza_negada
#print axioms alcanza_sinDato

end LexLean.Instancia
