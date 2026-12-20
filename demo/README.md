# Microdemostración declarativa

Ejemplo sintético didáctico, independiente del núcleo real y de Lean. No determina derecho vigente, hechos, validez jurídica ni prelación. No ejecuta texto de entrada ni llama a servicios. Exige Python 3.11 o posterior.

Desde esta carpeta:

```text
python -B -m unittest test_demo -v
python -B -m demo_publica ejemplo_umbral.json
python -B -m demo_publica ejemplo_conflicto.json
python -B -m demo_publica ejemplo_falta.json
python -B -m demo_publica ejemplo_invalido.json
```

El expediente contiene `hechos` (mapa de identificadores a `{tipo, valor}`, tipos `numero`, `booleano`, `texto`; `null` es desconocido), `reglas` (lista de `{id, acto, efecto, condiciones}`) y `conclusion` (`{acto, efecto, soporte}`). Los efectos son `permite` y `prohibe`. Cada condición es `{hecho, operador, valor}`; operadores numéricos `==`, `!=`, `>`, `>=`, `<`, `<=`; texto y booleanos solo `==` y `!=`. Todas las condiciones de una regla deben cumplirse. El soporte lista identificadores de reglas del mismo acto y efecto.

La salida JSON incluye estado, causa, hechos, identificadores de reglas y explicación. `invalido` indica fallo estructural; `conflicto_normativo` identifica reglas aplicables de efectos opuestos sobre el mismo acto; `falta_evidencia` exige abstenerse; `afirmacion_refutada` indica que no se cumple alguna regla invocada, **no** que la conclusión sea jurídicamente falsa; `afirmacion_respaldada` significa únicamente que todas las reglas invocadas se cumplen y no se detecta oposición aplicable o indeterminada en el expediente. Una regla opuesta indeterminada exige abstención. No se presume que el conjunto de reglas sea completo.

En el primer ejemplo hay cinco votos. La regla R-UMBRAL acepta cinco o más; la hipótesis atribuida a una IA requiere más de cinco y queda refutada para estos hechos. Para comparar respuestas de varias IA, proporcionar por separado una conclusión y su soporte formalizado para cada respuesta; el programa no interpreta lenguaje natural ni decide si la formalización es fiel. Para obtener respaldo con los mismos hechos, cambiar el soporte a `["R-UMBRAL"]`.
