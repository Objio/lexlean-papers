import Suplemento
open LexLean.Procedencia LexLean.Procedencia.Suplemento

def filas : List Nat := List.range 16
def texto (_ : Nat) : Nat := 0

-- Ocho etiquetas no alcanzan para distinguir dieciséis filas dentro de una clase.
example : (fibra filas texto 0).length ≤ (List.range (2^3)).length := by decide
example : maximoFibra filas texto ≤ 2^3 := by decide
example : indice filas texto 15 < 2^3 := by decide
example : recuperar filas texto 0 16 = some 0 := by decide
