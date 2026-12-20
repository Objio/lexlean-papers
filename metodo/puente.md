# Del pasaje al recibo de revisión

**Prueba de lectura.** El [artículo 69.10 de la Constitución de 2024](https://tribunalsitestorage.blob.core.windows.net/media/60020/constitucion-de-la-republica-dominicana-2024.pdf#page=24) sirve como control. Añadir una negación cambia el sentido. El adaptador rechaza el pasaje modificado aunque el número de artículo siga siendo correcto.

## Repetir la comparación

En Node.js 24, desde la raíz del repositorio, ejecute `node --test pruebas/puente.test.mjs`. Para comprobar sus dependencias ejecute `python -B verificar.py --hasta B3`. El [contrato](../contratos/review.schema.json) documenta el recibo.

```js
import { compilar } from './docs/puente.mjs'
const recibo = await compilar({norma, localizador, texto})
```

El adaptador espera tres cadenas propias y no vacías. La norma y el localizador admiten hasta 100 caracteres Unicode cada uno, y el pasaje hasta 16 000. Se fijan la entrada y el catálogo antes de esperar el cálculo de las huellas. El texto completo permanece fuera del recibo. La huella de entrada conserva diferencias de espacios. El cotejo del pasaje usa normalización NFC y unificación de espacios. La norma exige coincidencia exacta.

## Interpretar una salida

| Estado | Condición | Paso siguiente |
|---|---|---|
| `candidate` | Coinciden norma, localizador y huella de un perfil tipado | Comprobar edición, contexto, vigencia y significado |
| `abstain / text_mismatch` | El pasaje difiere de la referencia | Cotejar página, numeral, cortes y OCR |
| `abstain / quarantine` | La referencia está aislada por control de calidad | Investigar la procedencia |
| `abstain / unmapped` | No hay referencia en el catálogo | Conseguir la fuente y revisarla |
| `abstain / untyped_anchor` | Se identificó el pasaje sin una traducción tipada | Preparar la lectura formal |
| `abstain / ambiguous_anchor` | Hay más de una referencia para la clave | Desambiguar antes de avanzar |

El adaptador ofrece nueve perfiles constitucionales de investigación. Corresponden a 26.2, 69.6, 69.10, 74.3, 112, 113, 138.2, 185.2 y 188. La prueba pública de texto a recibo utiliza el 69.10. También se comprueba que cada perfil tiene un localizador único y su propia huella. Identificar un pasaje aislado no autentica el documento completo. Una pieza de otro documento podría reproducir las mismas palabras. Se necesitan la edición y la identidad del archivo para cualquier uso ulterior.

`compiler` identifica el adaptador JavaScript. `build_sha256` resume su manifiesto de versión, referencias y perfiles. El verificador de etapas cubre también los archivos ejecutables. `compile_run_id` identifica el recibo canónico sin ese propio campo. El compilador de investigación en Python tiene otra identidad. Para certificar un recorrido en él hay que repetirlo allí.

La aplicación nunca convierte `candidate` en admisión jurídica. La salida conserva `admitted=false`, `binding=false` y `proof_ref=null`. El mapa de dependencias del expediente muestra hipótesis de trabajo y tiene un procedimiento de evaluación diferente.
