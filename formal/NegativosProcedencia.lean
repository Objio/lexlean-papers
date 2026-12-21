import Procedencia
open LexLean.Procedencia

def filas : List Nat := [0, 1]
def texto (_ : Nat) : Nat := 7

-- Dos filas distintas dan la misma observación.
example : aciertos filas texto (primero filas texto) = 2 := by decide
example : abstenciones filas texto (seguro filas texto) = 1 := by decide
example : (claves filas texto).length = 2 := by decide
example : seguro filas texto 7 = some 0 := by decide
