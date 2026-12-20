# Una cita que cae en tres lugares distintos

[Artículo II](../papers/P2.md) · [Lector](https://objio.github.io/lexlean-papers/#pdf) · [Criterios y once huellas](../plan/disposiciones-v1.json) · [Recibo del segundo extractor](../evidencia/disposiciones.json)

**Abra la [Constitución de 2024](https://tribunalsitestorage.blob.core.windows.net/media/60020/constitucion-de-la-republica-dominicana-2024.pdf) en el lector y pulse Disposiciones.** Elija DT02. La remisión del artículo 128 incluye el numeral 2 y el literal d). El artículo tiene tres numerales con un literal d). Si conservamos solo el artículo y la letra, aparecen tres destinos. Conservar el numeral permite localizar un pasaje en la [página física 40, folio 42](https://tribunalsitestorage.blob.core.windows.net/media/60020/constitucion-de-la-republica-dominicana-2024.pdf#page=40). La otra edición constitucional mencionada en esa disposición queda pendiente de cotejo.

Este ensayo mide identificación documental. Incluso una cita perfectamente situada puede conducir a una interpretación equivocada. El revisor debe examinar la remisión, el texto del numeral completo, el régimen temporal y las premisas que condicionan su aplicación.

## Qué se encontró

La [edición de partida](https://github.com/Objio/lexlean-papers/tree/59f2909e09f780577b4f17bafe4b4291538b282b) conservaba el texto de diez transitorias y de la disposición final entre los tramos que quedaron fuera del índice de artículos. Una búsqueda por identificador devolvía **0 de 11**. La prueba se fijó [después del hallazgo y antes del cambio](https://github.com/Objio/lexlean-papers/commit/5911e7e597f7f30358f190120bc995640a877d3a). Es un estudio de un solo PDF de control. Conocer los resultados deseados permite corregir esta edición y limita cualquier inferencia sobre otros documentos.

| Localizadores del laboratorio | Página física | Folio impreso | Líneas de la extracción |
|---|---:|---:|---:|
| DT01 a DT07 | 76 | 78 | 13 a 34 |
| DT08 a DT10 | 77 | 79 | 2 a 10 |
| DF | 77 | 79 | 12 a 13 |

Los identificadores son locales. El lector conserva los 613 segmentos superpuestos de 278 artículos y los 103 tramos originales en `sin_clasificar`. Estos tramos reúnen 712 líneas. El desglose registra 12 del preámbulo, 214 de rúbricas, 31 de las transitorias, 2 del cuerpo de la final y 453 del cierre y las suscripciones. Las 33 líneas de las disposiciones forman un índice adicional. Contar sus 11 entradas otra vez como documentos o como artículos inflaría el corpus.

El archivo JSON conserva `lexleanrd.documento/1` y añade las propiedades opcionales `disposiciones` y `desglose` en la edición reconocida. La huella del índice histórico con sus pasajes y recibos y la huella de los tramos crudos permanecen idénticas. La mejora de señales lingüísticas cambia cuatro anotaciones y sus borradores, en 129, 129.4, 232 y 239. La exportación completa cambia de bytes.

## Dos comprobaciones diferentes

1. **Procedencia y límites.** PDF.js conserva el orden de las líneas extraídas. PyMuPDF ordena por página y geometría sin leer el JSON del primer extractor. Se cotejan 11 de 11 identificadores, páginas físicas, folios impresos, longitudes y SHA-256 de los textos normalizados. En ambos recorridos se conserva el marcador y se usa Unicode NFC, espacios consecutivos reducidos a uno y extremos sin espacios. El resultado suma 2.528 caracteres. Dos extractores del mismo PDF son una réplica interna de segmentación. Para corroborar la edición haría falta otra fuente con procedencia comprobada.
2. **Referencia y sentido.** La [segunda transitoria](https://tribunalsitestorage.blob.core.windows.net/media/60020/constitucion-de-la-republica-dominicana-2024.pdf#page=76) exige distinguir la letra dentro del numeral. El intervalo del literal d) va de 584 a 1.092 en el numeral normalizado, con inicio cero y fin excluido en unidades UTF-16. Se cotejan sus 508 caracteres y la página que lo contiene. El botón de descarga conserva el numeral completo. En la [décima transitoria](https://tribunalsitestorage.blob.core.windows.net/media/60020/constitucion-de-la-republica-dominicana-2024.pdf#page=77), la expresión «nunca más podrá» disparaba la señal de facultad. El lector reconoce ahora la negación y separa señales incompatibles cuando otra oración contiene una facultad.

| Origen | Destino documental | Página de entrada |
|---|---|---:|
| DT01 | Artículo 81 | 28 |
| DT02 | Artículo 128, numeral 2, literal d) | 40 |
| DT05 | Artículo 209 | 61 |
| DT06 | Artículo 272 | 74 |
| DT07 | Artículo 274 | 75 |

Las cinco referencias permiten navegar de ida y vuelta. El registro conserva `activa: false`. En los once pasajes el compilador se abstiene, no emite programa, deja el signo propuesto en nulo y exige revisión. Las señales de excepción y plazo guían la lectura y nunca acreditan la vigencia de una disposición concreta.

## Cómo repetir el control

Utilice el PDF público íntegro de la primera sección. El enlace de origen y la huella están en el plan. La demostración breve del lector usa otra huella y no contiene estas páginas. Para el control completo se usaron Python 3.13.11, Chrome, Playwright para Python y PyMuPDF 1.26.7. Ejecute desde la raíz con el archivo guardado como `constitucion-2024.pdf` y nombres nuevos de salida. El proceso necesita espacio temporal para Chrome.

```sh
node --test pruebas/disposiciones.test.mjs pruebas/remisiones.test.mjs
python -B -m unittest pruebas.complemento
python -B pruebas/extraer_disposiciones.py constitucion-2024.pdf --out recibo-local.json
python -B pruebas/disposiciones_navegador.py constitucion-2024.pdf --salida lectura-local.json
python -B pruebas/constitucion.py constitucion-2024.pdf lectura-local.json
python -B pruebas/mutaciones_constitucion.py constitucion-2024.pdf lectura-local.json
```

Compare `recibo-local.json` con el [recibo archivado](../evidencia/disposiciones.json). La prueba de navegador sirve la aplicación en la interfaz local y bloquea peticiones a otros destinos. Con `--publicado` usa la web de esta investigación. Comprueba 1.366, 390 y 320 píxeles de ancho, teclado, enlaces, página, descarga y limpieza al sustituir el documento. La exportación incluye el texto leído y debe conservarse localmente.

La batería completa exige rechazar **41 alteraciones**, las 16 originales y 25 sobre la ampliación. Borrar la negación, sustituir el numeral, recortar el literal, variar un folio o introducir autorización falsa impide aceptar el resultado. También se contrastó por separado una alteración de cada uno de los 103 tramos. La huella de conjunto detecta un cambio aun cuando el número de pasajes permanezca igual. Estas son pruebas de regresión sobre una edición conocida. El verificador general usa la muestra sin PDF y los recibos archivados. Las cuatro últimas órdenes repiten la extracción real y deben documentarse por separado.
