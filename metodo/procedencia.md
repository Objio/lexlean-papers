# ¿De qué norma salió esta prueba?

**Suplemento experimental del artículo III · LEXLEAN RD**

Un auditor recibe un archivo que dice que un requisito se cumple. Al reconstruirlo puede estar ante una actuación judicial o administrativa del artículo 69.10 o ante una materia de ley orgánica del artículo 112. Son preguntas distintas. Si se marca afirmativamente el único supuesto de cada perfil y se conservan solo los primeros objetivos de cálculo, el texto de esos objetivos coincide carácter por carácter.

La comparación es concreta. En la [Constitución dominicana de 2024](https://tribunalsitestorage.blob.core.windows.net/media/60020/constitucion-de-la-republica-dominicana-2024.pdf#page=24), abra el numeral 69.10 en la página 24. Compare con el [artículo 112 en la página 35](https://tribunalsitestorage.blob.core.windows.net/media/60020/constitucion-de-la-republica-dominicana-2024.pdf#page=35). El modelo reducido del primero pide identificar el tipo de actuación. El del segundo pregunta por la materia. El segundo perfil no resuelve por sí mismo si se reunió la mayoría de aprobación. La normalización posicional reemplaza ambos nombres por una primera celda. Si los dos valores son verdaderos, el cálculo ya no permite recuperar cuál de las dos preguntas se hizo.

**Objetivo del ensayo.** Determinar qué información conserva el paso de una declaración jurídica al programa de evaluación. El [plan exploratorio](../plan/procedencia-v1.json) se fijó después de observar los recuentos iniciales. Es una réplica interna con hipótesis conocidas y un documento elegido. Los límites se refieren a identificar la entrada original, sin medir aciertos de sentencias.

[Probar con el lector](https://objio.github.io/lexlean-papers/#pdf) · [Examinar las 240 entradas](../evidencia/filas_procedencia.csv) · [Resultados completos](../evidencia/procedencia.json)

## Dos maneras de no saber

Considere una actuación administrativa. Si el remitente deja sin aportar la premisa, el siguiente paso razonable puede ser pedir el documento. Si entrega una respuesta explícita de incertidumbre, interesa conocer por qué las pruebas no bastan. En ambos casos el motor usa el valor lógico desconocido. El expediente debe conservar la diferencia.

| Declaración | Presente | Valor para el cálculo |
|---|---|---|
| Sí | 1 | verdadero |
| No | 1 | falso |
| Se desconoce | 1 | desconocido |
| Sin aportar | 0 | desconocido |

El [registro tipado](../formal/Registro.lean) conserva la coordenada, el nombre, la presencia y el valor de cada premisa. El lector de ese registro rechaza el intento de declarar una respuesta afirmativa o negativa y marcarla ausente a la vez. También se demuestra que leer lo recién registrado recupera la declaración. Conservar una huella únicamente en un comentario habría dejado ese vínculo fuera de la obligación formal.

## Qué cambia en la práctica

1. Abra el [lector de PDF](https://objio.github.io/lexlean-papers/#pdf), cargue el ejemplo y revise el artículo 69.10. Alterne entre **Sin aportar** y **Desconocido**. Compare la evaluación y la declaración descargada.
2. Con el original de 96 páginas, busque el [artículo 138.2](https://tribunalsitestorage.blob.core.windows.net/media/60020/constitucion-de-la-republica-dominicana-2024.pdf#page=43). En el perfil, suponga que hay procedimiento para un acto administrativo y que la persona está interesada. Varíe únicamente la excepción legal.
3. Si se descarta la excepción, el modelo permite la activación condicional. Si se confirma, la bloquea. Si queda en duda, la cuestión permanece abierta. Ahora niegue uno de los dos requisitos positivos y conserve la duda sobre la excepción. La vía queda bloqueada porque falla un requisito necesario.

**Cambio mínimo.** Con los dos requisitos afirmados y una excepción confirmada, cambiar esa única respuesta bastaría dentro del modelo. Sería rectificar un dato, algo muy distinto de completar información faltante. La [búsqueda de alternativas](../docs/revision.mjs) separa ambos costes, enumera todas las alternativas mínimas y nunca modifica la declaración del usuario. Si las premisas existentes impiden el cambio, lo indica. El lector no da autorización para alterar hechos.

## El censo finito

Se mantienen fijos el documento, el pasaje y la revisión de cada uno de los nueve perfiles del catálogo. Cada posición admite los cuatro estados indicados. Se recorre íntegramente el producto cartesiano por perfil y se suman las filas. Cada fila aparece una vez. Las fuentes se identifican en el [catálogo](../docs/anclas.mjs) y las combinaciones se pueden cotejar en el [CSV](../evidencia/filas_procedencia.csv).

La observación **G** contiene las obligaciones que calculan el resultado del árbol y del programa de instrucciones. Añadir la tercera obligación de no admisión mantiene la misma partición en estas entradas. **P** identifica el perfil. **M** marca qué posiciones se aportaron. Las observaciones se agrupan por igualdad del texto y las coordenadas indicadas. La comprobación compara qué filas se agrupan, además de contar los grupos.

| Información que recibe el auditor | Grupos distintos | Errores mínimos si siempre responde | Abstenciones mínimas para cero errores | Mayor grupo |
|---|---:|---:|---:|---:|
| G | 66 | 174 | 232 | 16 |
| G y P | 111 | 129 | 200 | 8 |
| G y M | 148 | 92 | 176 | 4 |
| G, P y M | 240 | 0 | 0 | 1 |

El denominador de las dos columnas centrales es siempre 240. El auditor de la tabla es un reconstructor determinista que solo observa la información indicada. Si pudiera consultar el expediente completo o contar con pistas auxiliares, el problema sería distinto.

### La cuenta a mano

En G hay 8 grupos de una entrada, 24 de dos, 24 de cuatro, 9 de ocho y 1 de dieciséis. Así se obtienen 66 grupos y 240 entradas. Si el reconstructor debe elegir, puede acertar como máximo una vez por grupo, es decir, 66 veces. El mínimo de errores es 240 − 66 = **174**. La estrategia que elige un representante por grupo alcanza el límite.

Para garantizar cero errores, el reconstructor debe abstenerse en todas las filas de los grupos ambiguos. Solo ocho son únicas. Quedan 240 − 8 = **232** abstenciones obligadas. Una estrategia que responde exactamente en los grupos unitarios alcanza ese límite. [Procedencia.lean](../formal/Procedencia.lean) demuestra los enunciados generales, sus condiciones de aplicación y las estrategias que alcanzan las cotas.

El grupo mayor aparece al comparar los perfiles 26.2 y 74.3, cada uno con tres valores lógicos desconocidos. Cada posición puede estar ausente o constar como dudosa. Hay dos perfiles y ocho combinaciones de presencia en cada uno. Identificar la fila dentro de ese grupo exige distinguir dieciséis posibilidades.

**Cuatro bits adicionales bastan y son necesarios en el peor caso**, si emisor y lector usan el mismo catálogo, la misma partición y el mismo orden de sus filas. Tres bits permiten ocho etiquetas. Cuatro permiten dieciséis. El [teorema del alfabeto auxiliar](../formal/Suplemento.lean) justifica ambas direcciones. La cota deja fuera el coste de transmitir el catálogo, identificar la edición, autenticar el documento o explicar el significado de una regla. El registro legible usa más espacio deliberadamente.

### El límite en una instancia concreta

Podemos hacer la cuenta sin fiarnos de una suma escrita en la conclusión. En la [construcción canónica](../formal/CanonicoBase.lean) una entrada es un par de naturales. La primera coordenada identifica su grupo, la segunda su posición dentro de él. Ver únicamente la primera coordenada representa la pérdida de información. Para las multiplicidades de G, [Lean construye las fibras](../formal/CanonicoFibra.lean) y [demuestra las dos cotas, las estrategias que las alcanzan y los límites de tres y cuatro bits](../formal/Canonico.lean). La demostración obtiene del censo las 240 entradas distintas, los 66 grupos y las 232 entradas ambiguas.

El [control de correspondencia](../pruebas/canonico.py) regenera los objetivos y las filas del CSV. Agrupa por igualdad del texto completo, ordena los grupos por tamaño y primera aparición y comprueba cada posición. Lean verifica por igualdad definicional que la lista de pares obtenida así coincide con la construcción canónica. Alterar una posición en la tabla o un par en la lista debe producir un rechazo. La lectura del PDF, la asignación semántica de cada premisa y el paso de texto a coordenadas siguen fuera del núcleo de Lean. Es posible equivocarse en esos pasos y aun así demostrar correctamente una propiedad de la lista resultante.

## Verificación y límites

La [réplica con el PDF](../evidencia/revision_pdf.json) examinó cinco obligaciones por cada una de las 240 entradas. Las dos adicionales vinculan los datos de origen y la reconstrucción con la instancia. Se comprobaron 1.200 objetivos en cada una de dos ejecuciones, con Lean 4.24.0 y Lean 4.37.1. Se trata de los mismos objetivos. Los resultados fueron 9 activaciones condicionales, 129 bloqueos y 102 cuestiones abiertas. En las 240 filas el sistema se abstuvo de decidir el caso. Esta abstención jurídica es independiente de la abstención del reconstructor en la tabla.

La verificación distingue tres tareas.

- **Demostración.** Lean comprueba las cotas generales y las declaraciones de cada instancia. Ninguna declaración demuestra que el hecho ocurrió o que la interpretación elegida es la única admisible.
- **Medición.** Los programas en [JavaScript](../docs/censo.mjs) y [Python](../conjeturas/procedencia.py) calculan y contrastan las particiones. Los conteos dependen del emparejamiento de pasajes y perfiles del catálogo. Un censo de valores hipotéticos no permite inferir una tasa de error de jueces reales.
- **Procedencia.** El lector distingue la solicitud, la revisión de hechos y la ejecución. El cotejo de bytes comprueba que se reprodujo un archivo concreto. La identificación de un archivo por su huella no autentica al emisor ni determina su vigencia.

## Reproducción

Utilice los requisitos de la [guía del proyecto](../README.md). Desde la raíz, los primeros comandos contrastan las particiones y la tabla. El tercero ejecuta la cadena completa con Lean instalado.

```sh
python -B -m unittest pruebas.contraste_procedencia pruebas.tabla_procedencia
node --test pruebas/revision.test.mjs pruebas/censo.test.mjs
python -B verificar.py --lean lean
```

Para la réplica documental adicional, descargue la Constitución enlazada al inicio y exporte el análisis completo del [lector](https://objio.github.io/lexlean-papers/#pdf). Guarde los dos archivos como `constitucion.pdf` y `lectura.json`. El programa coteja la edición y la correspondencia de los pasajes.

```sh
python -B pruebas/replica_pdf.py constitucion.pdf lectura.json --lean lean --comprobar
```

En una revisión individual, guarde el recibo, la solicitud y la instancia de la misma ejecución con los nombres siguientes. Conserve la solicitud aparte para poder controlar posteriormente una sustitución. Si usó el ejemplo del lector, sustituya el PDF por `docs/ejemplo.pdf`.

```sh
python -B comprobar_revision.py recibo.json --solicitud solicitud.json --instancia instancia.lean --pdf constitucion.pdf --lean lean
```

El comprobador regenera el código desde el catálogo y los valores aceptados. Compara la instancia descargada como datos y ejecuta el texto reconstruido localmente. No hace falta ejecutar código desconocido recibido con un expediente.

## Qué contrastar después

El [modelo de procedencia del W3C](https://www.w3.org/TR/prov-dm/) separa entidades, actividades y agentes. El problema más acotado de este estudio es saber si se puede recuperar una declaración concreta. El trabajo de [Sadowski y Chudziak](https://arxiv.org/abs/2509.00710) investiga el razonamiento jurídico con representaciones formalizadas. [Amrollahi, Lopez y Barrett](https://arxiv.org/abs/2604.25031) estudian la fidelidad al regresar de una representación formal. Aquí medimos el regreso a las coordenadas declaradas y dejamos abierta la fidelidad semántica de la primera traducción.

La siguiente réplica debería fijar el método antes del contraste, incorporar una edición distinta, someter las correspondencias a revisión independiente y mantener oculta al traductor la decisión usada para evaluar. Un caso decisivo sería que dos juristas propusieran lecturas distintas del mismo pasaje. La herramienta tendría que preservar el desacuerdo incluso si las consecuencias calculadas coinciden.
