# ¿Cuánto cuesta olvidar quién preside?

**Dos votaciones dan tres a tres.** En una, la presidencia votó a favor. En la otra votó en contra. Un sistema que recibe solo los totales observa exactamente la misma entrada. Bajo una regla que usa el sentido del voto presidencial para deshacer el empate, tiene que equivocarse al menos una vez o dejar las dos sin decidir.

[Intercambiar dos votos](https://objio.github.io/lexlean-papers/#desempate) · [Artículo IV, sección 3](../papers/P4.md#3-una-excepción-cambia-de-alcance) · [Protocolo fijado en Git](https://github.com/Objio/lexlean-papers/blob/9f8c82514bb432232cdac3bc2ce8c516b54bf606/plan/desempate-v1.json) · [Resultados](../evidencia/coste-consejo.json)

## Primer control jurídico

Antes de intentar resolver un empate hay que identificar qué se decide.

- Los [artículos 178 y 179 de la Constitución](https://tribunalsitestorage.blob.core.windows.net/media/60020/constitucion-de-la-republica-dominicana-2024.pdf#page=54) fijan la integración del Consejo Nacional de la Magistratura y distinguen sus funciones.
- La [Ley 138-11, arts. 11 y 12](https://cnm.gob.do/Documents/GetDocument?reference=82c4db37-6d26-4771-81b6-b767d8a399f6#page=4) plantea las condiciones de asistencia y decisión. En la [reforma 1-25, art. 5](https://www.cnm.gob.do/Documents/GetDocument?reference=dfd85ec9-2b30-489d-a72d-b2fc4c07f99a#page=5), el art. 35.4 de la ley modificada introduce un mínimo de cinco votos para las designaciones allí reguladas. La [reforma del art. 16](https://www.cnm.gob.do/Documents/GetDocument?reference=dfd85ec9-2b30-489d-a72d-b2fc4c07f99a#page=4) también obliga a revisar los supuestos de abstención de un integrante.
- En el reglamento, los [arts. 10 y 11](https://cnm.gob.do/Documents/GetDocument?reference=e27fd2b0-9354-4502-a783-8c5fc9658c0d#page=4) aparecen en el capítulo de las altas cortes. Los [arts. 43 y 44](https://cnm.gob.do/Documents/GetDocument?reference=e27fd2b0-9354-4502-a783-8c5fc9658c0d#page=12) pertenecen al capítulo del procurador general y los procuradores adjuntos. El art. 44 incorpora una condición sobre la participación de toda la matrícula en el empate.

Una diferencia de redacción entre capítulos no demuestra que dos reglas rijan el mismo acto. La validación aplicada exige fijar acto, órgano, convocatoria, texto vigente, ámbito y relación de jerarquía. En particular, un resultado afirmativo del predicado experimental de desempate no certifica que baste para una designación. Las versiones, las abstenciones de miembros y el efecto exacto del voto calificado requieren revisión jurídica propia.

## Diseñar un contraste que se pueda perder

El ejemplo del artículo IV y los tamaños de las clases ya se conocían al fijar el plan. La extensión pregunta por el **mejor resultado posible de cualquier función determinista** de los totales. El plan antecede en Git al cálculo de esa frontera. Los datos del piloto orientaron la predicción. No hubo muestra externa reservada.

Suponemos ocho integrantes. Quien preside participa y vota a favor o en contra. Los otros siete pueden votar a favor, votar en contra o faltar. Dos convocatorias y esos estados producen 2 × 2 × 3⁷ = 8.748 perfiles, todos con el mismo peso. Los perfiles sin quórum se conservan. Ningún integrante presente se abstiene en el modelo. La abstención del **sistema** significa que retiene su respuesta.

| Lectura | Condición experimental, además del quórum | Admisiones |
|---|---|---:|
| Umbral | Al menos cinco votos favorables | 536 |
| Amplia | Umbral o empate con voto presidencial afirmativo | 816 |
| Restringida | Umbral o empate con voto presidencial afirmativo y ocho presentes | 606 |

Para el quórum asumimos ocho presentes en primera convocatoria y seis o más en segunda. Solo se modifican las condiciones mostradas. Las diferencias miden sensibilidad del modelo. Para decidir qué lectura es defendible en cada acto hay que volver al bloque normativo.

## El dato ausente impone un límite

El observador conoce la convocatoria, cuántos asistieron y cuántos votaron a favor. Esto deja 88 observaciones. Distinguir el sentido del voto presidencial produce 144. En la lectura amplia hay tres grupos en los que la misma observación exige respuestas opuestas.

| Convocatoria | Presentes | A favor | Perfiles que exigen admitir | Perfiles que exigen rechazar |
|---|---:|---:|---:|---:|
| Primera | 8 | 4 | 35 | 35 |
| Segunda | 8 | 4 | 35 | 35 |
| Segunda | 6 | 3 | 210 | 210 |

En cada empate de ocho el recuento depende de elegir tres o cuatro votos favorables de los siete que quedan al fijar el voto presidencial. Ambas combinaciones dan 35. Con seis presentes se eligen dos ausentes entre siete y luego dos o tres votos afirmativos entre los otros cinco. Cada signo aporta 21 × 10 = 210 perfiles. En la lectura restringida el último grupo es homogéneo. En la de umbral lo son todos.

Sea E el número de decisiones erróneas y A el de abstenciones del sistema. En un grupo con w asignaciones de cada signo la misma respuesta afirmativa o negativa cuesta w errores. Abstenerse cuesta 2w abstenciones. Así, **2E + A = 2w** dentro de cada grupo equilibrado. Sumar los demás perfiles solo puede aumentar el coste. En los grupos homogéneos basta emitir el resultado común.

| Regla | Cota | Si hay que responder siempre | Si se exigen cero errores |
|---|---|---:|---:|
| Amplia | 2E + A ≥ 560 | 280 errores | 560 abstenciones |
| Restringida | 2E + A ≥ 140 | 70 errores | 140 abstenciones |
| Umbral | 2E + A ≥ 0 | 0 errores | 0 abstenciones |

La desigualdad es necesaria, pero no todo punto sobre la recta se alcanza. La acción se aplica a un grupo completo. Por ejemplo, (210, 175) satisface la igualdad amplia y es imposible. Se puede omitir un grupo de 70, otro de 70 o uno de 420 perfiles. Ninguna suma de esos pesos da 210.

**Frontera completa en el orden (abstenciones, errores).** Para la lectura amplia se obtiene (0, 280), (70, 245), (140, 210), (420, 70), (490, 35) y (560, 0). Para la restringida se obtiene (0, 70), (70, 35) y (140, 0). Si se conoce el sentido presidencial, las tres lecturas admiten (0, 0). La mejora se refiere a reproducir un predicado fijado. Una regla mal elegida se podría reproducir con la misma exactitud.

## Cómo comprobarlo

1. [Enumerar asignaciones y ponderar clases](../conjeturas/consejo.py). El [registro de las 144 clases](../evidencia/consejo.json) permite inspeccionar las multiplicidades y 630 intercambios dirigidos desde los 210 perfiles discrepantes. Cada intercambio conserva los totales y cambia dos votos. Un solo cambio no conserva el marcador.
2. [Calcular la frontera](../conjeturas/coste_consejo.py). Tras cada observación, una solución que ya tiene más errores y no menos abstenciones puede descartarse. Las observaciones siguientes suman los mismos costes a cualquiera de los dos prefijos. Se contrasta el cálculo con la enumeración de acciones en los grupos mixtos y se aplica una política testigo por punto a los 8.748 perfiles originales.
3. [Examinar las equivalencias](../formal/Consejo.lean) y [las cotas y los testigos](../formal/CosteConsejo.lean). El [recuento por recurrencia](../formal/ConteoConsejo.lean) demuestra la equivalencia con la enumeración de las listas de votos, su exhaustividad y la ausencia de duplicados. Calcula los seis pesos que se usan en los grupos mixtos. La [demostración sobre las 8.748 asignaciones](../formal/GlobalConsejo.lean) define los errores y las abstenciones mediante recuentos individuales. Prueba que el universo es exhaustivo y sin duplicados, y que los grupos se pueden separar sin solapamiento. Los teoremas finales demuestran que un par de costes está en la lista si y solo si puede alcanzarse y ningún decisor puede mejorar un coste sin aumentar el otro. El [control de Lean](../pruebas/desempate.py) inspecciona las dependencias de 78 enunciados, coteja las dos listas de puntos con las obtenidas en Python y exige rechazar catorce afirmaciones falsas. La igualdad de números entre dos programas no equivale a una demostración de la corrección de sus implementaciones.
4. [Recalcular en el navegador](../docs/desempate.mjs). La interfaz aplica factoriales a las distribuciones de votos y vuelve a construir las fronteras, que compara con el registro. También calcula los errores y las reservas de cada política testigo. Una política que ordenase abstenerse en los tres grupos y declarase 280 errores sin reservas interrumpe el ejercicio, aunque la tabla de costes por sí sola sea correcta.

Desde la raíz de la edición, con Python 3.11 o posterior, Node 24 y Lean 4.24.0, ejecute estas órdenes.

```sh
python -B -m unittest discover -s conjeturas -p "*consejo.py"
python -B pruebas/desempate.py lean
node --test pruebas/desempate.test.mjs
```

El [plan](../plan/desempate-v1.json) fija una pérdida y un conjunto de datos observables. Una regla que leyera también la identidad de otros votantes, aleatorizara las decisiones o cambiara los pesos del dominio requeriría su propio análisis. Con la información y los predicados declarados, la diferencia entre 280 errores y ninguno depende de un dato que el expediente debe conservar.
