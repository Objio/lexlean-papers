# Qué puede contrastar el lector

Cada manuscrito describe un corte experimental. Los resultados conservan sus denominadores y sus límites. Los materiales compartidos aquí cubren una parte de los controles de la investigación.

| Estudio | Material disponible | Límite |
|---|---|---|
| I · Estado de la ciencia | [Fichas](literatura/fichas.csv), [criterios de selección](literatura/alcance.md), [rúbrica](literatura/rubrica.md) y [clasificación](literatura/clasificacion.csv) | Muestra dirigida. La revisión sistemática sigue pendiente. |
| II · Codificación | [Identidad documental](corpus/resumen.json), [ensayo constitucional](recorrido-01.md) y [controles negativos](../pruebas/mutaciones_constitucion.py) | No contiene expedientes, ubicaciones de almacenamiento ni ediciones binarias. |
| III · Compilador | [Prueba de preservación en Lean](../formal/ReviewIR.lean), [expediente](../metodo/derivacion.md) e [identificación](../metodo/identificacion.md) | La equivalencia se refiere a la semántica definida en el archivo. La traducción de la ley requiere revisión independiente. |
| IV · Experimentos | [Quórum](../formal/Quorum.lean), [desempate y pérdida](../metodo/desempate.md), [rutas y fechas](../metodo/administracion.md) | Modelo matemático. El contraste con decisiones reales está pendiente. |
| V · Evaluación | [Doce cuestiones](../metodo/ensayo.md), [piloto, ajuste y validación](../metodo/calibracion.md), [diseño rechazado](../metodo/seleccion.md) y [tabla de planificación](potencia/ejemplo_analitico.csv) | Simulaciones. Falta la evaluación con juristas. |

Los manuscritos mencionan registros de ejecución, experimentos de desarrollo y materiales de custodia. La referencia a un resultado previo no sustituye la repetición independiente. Esta edición conserva los resultados declarados en cada estudio. Omite enlaces de trabajo restringidos. No distribuye datos de clientes.

## Lectura por sección

El [índice](../INDICE.md) enlaza cada pregunta con su ejemplo y su evidencia, e indica los límites de reproducción. La [edición estructurada](../docs/conocimiento.json) incorpora las huellas de los manuscritos y materiales. Desde la raíz se puede contrastar el catálogo con `python -B pruebas/serie.py`. La [verificación completa](../PROGRAMA.md) revisa dependencias y vuelve a ejecutar las pruebas. La [repetición de las simulaciones](../metodo/calibracion.md) es una tarea separada.

## Lectura en Lean

Desde la raíz, con Lean 4 instalado, ejecute cada archivo por separado.

```bash
lean formal/ReviewIR.lean
lean formal/Quorum.lean
python -B pruebas/identificacion.py lean
python -B pruebas/desempate.py lean
```

El artículo III documenta el entorno Lean 4.24.0. El lector puede inspeccionar `stackLaw`, `preserve` y `informationLaw`. El artículo IV distingue la mayoría estricta de la inclusiva. Sus mínimos son funciones de la composición del órgano.

## Repetir una conclusión completa del ejemplo

El [expediente de tres partes](../metodo/derivacion.md) permite seguir la derivación desde las pruebas declaradas hasta las alternativas mínimas. La [entrada](../ejemplos/derivacion/solicitud.json), la [instancia Lean](../ejemplos/derivacion/instancia.lean) y el [resultado](../ejemplos/derivacion/resultado.json) se publican juntos. Los controles están en [la prueba de instancias](../pruebas/instancia.py) y [el contraste de las tablas](../pruebas/derivacion.test.mjs).
