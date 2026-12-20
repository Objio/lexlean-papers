import Nucleo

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
