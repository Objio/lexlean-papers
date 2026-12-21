import ReviewIR

namespace Lexlean.Registro
open Lexlean.ReviewIR
set_option autoImplicit false

-- La presencia es evidencia distinta del valor lógico.
inductive Dato where
  | omitido | dudoso | si | no
  deriving DecidableEq, Repr

def comprimir : Dato → Bool × Tri
  | .omitido => (false, .unknown)
  | .dudoso => (true, .unknown)
  | .si => (true, .yes)
  | .no => (true, .no)

def leerDato : Bool × Tri → Option Dato
  | (false, .unknown) => some .omitido
  | (true, .unknown) => some .dudoso
  | (true, .yes) => some .si
  | (true, .no) => some .no
  | _ => none

theorem recuperar_dato (d : Dato) : leerDato (comprimir d) = some d := by
  cases d <;> rfl

theorem dato_inyectivo {d e : Dato} (h : comprimir d = comprimir e) : d = e := by
  have hh := congrArg leerDato h
  rw [recuperar_dato, recuperar_dato] at hh
  exact Option.some.inj hh

theorem omision_y_duda :
    (comprimir .omitido).2 = (comprimir .dudoso).2 ∧
    comprimir .omitido ≠ comprimir .dudoso := by decide

theorem rechaza_ausencia_incoherente (v : Tri) (h : v ≠ .unknown) :
    leerDato (false,v) = none := by
  cases v with
  | yes | no => rfl
  | unknown => exact False.elim (h rfl)

-- Estos campos identifican la declaración. Ninguno autentica a su autor.
structure Origen where
  archivo : String
  pagina : Nat
  tramo : String
  fuente : String
  edicion : String
  articulo : String
  paginaOriginal : Nat
  pasaje : String
  revision : String
  entrada : String
  ejecucion : String
  revisionHechos : String

structure Declaracion where
  origen : Origen
  supuestos : List (String × Dato)

structure Acta where
  origen : Origen
  celdas : List (String × Bool × Tri)

def grabarCeldas (xs : List (String × Dato)) : List (String × Bool × Tri) :=
  xs.map (fun p => (p.1, comprimir p.2))

def abrirCeldas : List (String × Bool × Tri) → Option (List (String × Dato))
  | [] => some []
  | (k, p) :: xs => do
    let d ← leerDato p
    let ds ← abrirCeldas xs
    return (k,d) :: ds

theorem celdas_reversibles (xs : List (String × Dato)) :
    abrirCeldas (grabarCeldas xs) = some xs := by
  induction xs with
  | nil => rfl
  | cons x xs ih =>
    rcases x with ⟨k,v⟩
    change abrirCeldas ((k, comprimir v) :: grabarCeldas xs) = some ((k,v)::xs)
    rw [abrirCeldas, recuperar_dato, ih]
    rfl

def registrar (d : Declaracion) : Acta := ⟨d.origen, grabarCeldas d.supuestos⟩

def reabrir (a : Acta) : Option Declaracion :=
  (abrirCeldas a.celdas).map (fun xs => ⟨a.origen, xs⟩)

theorem recuperar_declaracion (d : Declaracion) : reabrir (registrar d) = some d := by
  simp only [reabrir, registrar, celdas_reversibles]
  rfl

theorem registro_inyectivo {d e : Declaracion} (h : registrar d = registrar e) : d = e := by
  have hh := congrArg reabrir h
  rw [recuperar_declaracion, recuperar_declaracion] at hh
  exact Option.some.inj hh

def entorno (a : Acta) (i : Nat) : Tri :=
  match a.celdas[i]? with
  | none => .unknown
  | some t => t.2.2

def hechos (d : Declaracion) (i : Nat) : Tri :=
  match d.supuestos[i]? with
  | none => .unknown
  | some t => (comprimir t.2).2

-- La equivalencia vale para cualquier árbol y cualquier longitud de traza.
theorem misma_evaluacion (d : Declaracion) (e : Expr) :
    machine (entorno (registrar d)) e = some (denote (hechos d) e) := by
  have h : entorno (registrar d) = hechos d := by
    funext i
    simp only [entorno, registrar, grabarCeldas, List.getElem?_map, hechos]
    cases d.supuestos[i]? <;> rfl
  rw [h, preserve]

end Lexlean.Registro
