# Qué puede contrastar el lector

Cada manuscrito describe un corte experimental. Los resultados conservan sus denominadores y sus límites. Los materiales compartidos aquí cubren una parte de los controles de la investigación.

| Estudio | Material disponible | Límite |
|---|---|---|
| I · Estado de la ciencia | [Fichas](literatura/fichas.csv), [criterios de selección](literatura/alcance.md), [rúbrica](literatura/rubrica.md) y [clasificación](literatura/clasificacion.csv) | Muestra dirigida. La revisión sistemática sigue pendiente. |
| II · Codificación | [Recuento agregado de identidad documental](corpus/resumen.json) | No contiene expedientes, ubicaciones de almacenamiento ni ediciones binarias. |
| III · Compilador | [Prueba de preservación en Lean](../formal/ReviewIR.lean) | La equivalencia se refiere a la semántica definida en el archivo. La traducción de la ley requiere revisión independiente. |
| IV · Experimentos | [Quórum y mínimos de voto](../formal/Quorum.lean) | Modelo matemático. El contraste con decisiones reales está pendiente. |
| V · Evaluación | [Tabla de planificación](potencia/ejemplo_analitico.csv) | Simulaciones. Falta la evaluación con juristas. |

Los manuscritos mencionan registros de ejecución, experimentos de desarrollo y materiales de custodia. La referencia a un resultado previo no sustituye la repetición independiente. Esta edición conserva los resultados declarados en cada estudio. Omite enlaces de trabajo restringidos. No distribuye datos de clientes.

## Lectura en Lean

Desde la raíz, con Lean 4 instalado, ejecute cada archivo por separado.

```bash
lean formal/ReviewIR.lean
lean formal/Quorum.lean
```

El artículo III documenta el entorno Lean 4.24.0. El lector puede inspeccionar `stackLaw`, `preserve` y `informationLaw`. El artículo IV distingue la mayoría estricta de la inclusiva. Sus mínimos son funciones de la composición del órgano.

## Repetir una conclusión completa del ejemplo

El [expediente de tres partes](../metodo/derivacion.md) permite seguir la derivación desde las pruebas declaradas hasta las alternativas mínimas. La [entrada](../ejemplos/derivacion/solicitud.json), la [instancia Lean](../ejemplos/derivacion/instancia.lean) y el [resultado](../ejemplos/derivacion/resultado.json) se publican juntos. Los controles están en [la prueba de instancias](../pruebas/instancia.py) y [el contraste de las tablas](../pruebas/derivacion.test.mjs).
