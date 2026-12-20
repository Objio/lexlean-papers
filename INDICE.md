# Guía de lectura de LEXLEAN RD

Segunda edición · Cinco artículos en revisión · 31 secciones

**¿Puede un sistema acertar todos los fallos por una razón equivocada?** En el [experimento de las dos reglas](metodo/identificacion.md) basta cambiar una condición del permiso. El fallo sigue igual en las cuatro combinaciones. La diferencia aparece al examinar qué regla se activó.

[Explorar el caso y buscar por pregunta](https://objio.github.io/lexlean-papers/#biblioteca) · [Índice para programas](docs/conocimiento.json) · [Autoría y contribuciones](AUTORIA.md)

Cada fila enlaza con el pasaje del manuscrito y un primer material de contraste. El índice interactivo añade premisas, ejemplos, límites y rutas de réplica. La etiqueta describe el alcance de la afirmación indicada en la guía, sin extenderlo a todo el artículo. Una prueba formal se refiere al modelo. La validación jurídica externa está pendiente.

## P1 · ¿Qué puede demostrar una máquina sobre el derecho?

[Manuscrito](papers/P1.md) · [PDF](papers/P1.pdf)

| Pregunta | Alcance | Material |
|---|---|---|
| [P1.1 · ¿Puede una fórmula equivocada superar millones de pruebas?](papers/P1.md#1-un-caso-en-el-que-todas-las-pruebas-disponibles-engañan) | Resultado finito | [Caso de cinco votos](demo/ejemplo_umbral.json) |
| [P1.2 · ¿Cómo comparar investigaciones que miden cosas diferentes?](papers/P1.md#2-pregunta-selección-y-método-de-lectura) | Revisión | [Selección y exclusiones](evidencia/literatura/alcance.md) |
| [P1.3 · ¿Qué cambia cuando se añade un comparador justo?](papers/P1.md#3-evidencia-por-etapa) | Revisión | [Rúbrica de lectura](evidencia/literatura/rubrica.md) |
| [P1.4 · ¿Cuántos trabajos reúnen las tres pruebas buscadas?](papers/P1.md#4-resultados-de-la-clasificación) | Revisión | [Clasificación por dimensiones](evidencia/literatura/clasificacion.csv) |
| [P1.5 · ¿Un motor más detallado cubre más cuestiones sin elevar el riesgo?](papers/P1.md#5-una-hipótesis-refutable-de-cobertura) | Propuesta | [Rúbrica de lectura](evidencia/literatura/rubrica.md) |
| [P1.6 · ¿Cómo se pone a prueba una promesa tan amplia como impedir un error?](papers/P1.md#6-consecuencias-para-el-diseño-de-la-serie) | Propuesta | [Dos fundamentos, un mismo fallo](metodo/identificacion.md) |

## P2 · Del documento a una regla que pueda discutirse

[Manuscrito](papers/P2.md) · [PDF](papers/P2.pdf)

| Pregunta | Alcance | Material |
|---|---|---|
| [P2.1 · ¿Qué información debe conservarse para discutir una regla?](papers/P2.md#1-pregunta-y-objetivos-de-refutación) | Propuesta | [Identidad documental](evidencia/corpus/resumen.json) |
| [P2.2 · ¿Basta el número para encontrar el documento correcto?](papers/P2.md#2-materiales-y-procedencia) | Resultado finito | [Identidad documental](evidencia/corpus/resumen.json) |
| [P2.3 · ¿Una cadena de remisiones convierte todos sus pasos en una sola regla?](papers/P2.md#3-experimento-con-remisiones) | Resultado finito | [Identidad documental](evidencia/corpus/resumen.json) |
| [P2.4 · ¿Qué ocurre si no sabemos si existe una excepción legal?](papers/P2.md#4-anotar-una-interpretación-discutible) | Propuesta | [Valoración de la prueba](metodo/expedientes.md) |
| [P2.5 · ¿Cómo detectar lo que un extractor nunca propuso?](papers/P2.md#5-protocolo-de-revisión-y-criterios-de-fallo) | Protocolo | [De la fuente a la regla](metodo/puente.md) |
| [P2.6 · ¿Una visualización bonita demuestra que el mapa jurídico es correcto?](papers/P2.md#6-límites-y-réplica) | Resultado finito | [Identidad documental](evidencia/corpus/resumen.json) |

- **P2.3** · Se comparte el resumen de identidad y la lógica de lectura. Faltan los testigos originales de remisiones.

## P3 · Qué conserva un compilador jurídico

[Manuscrito](papers/P3.md) · [PDF](papers/P3.pdf)

| Pregunta | Alcance | Material |
|---|---|---|
| [P3.1 · ¿Demostrar el compilador demuestra también que la regla es correcta?](papers/P3.md#1-objetos-de-la-prueba) | Prueba formal | [Preservación en Lean](formal/ReviewIR.lean) |
| [P3.2 · ¿Es lo mismo una premisa desconocida que un programa roto?](papers/P3.md#2-lenguaje-y-ejecución) | Prueba formal | [Preservación en Lean](formal/ReviewIR.lean) |
| [P3.3 · ¿Qué conserva exactamente la prueba de Lean?](papers/P3.md#3-demostración-y-frontera-de-confianza) | Prueba formal | [Preservación en Lean](formal/ReviewIR.lean) |
| [P3.4 · ¿Coinciden Python y Lean en los perfiles ensayados?](papers/P3.md#4-contraste-con-la-implementación-ejecutable) | Resultado finito | [Preservación en Lean](formal/ReviewIR.lean) |
| [P3.5 · ¿Qué significa que un recibo dé apoyo a una garantía?](papers/P3.md#5-un-recibo-dos-formas-de-lectura) | Prueba formal | [Ocho teoremas de identificación](formal/Identificacion.lean) |
| [P3.6 · ¿Qué debe revisar otro equipo antes de confiar en el resultado?](papers/P3.md#6-límites-de-la-demostración-y-propuesta-de-réplica) | Protocolo | [Controles por instancia](pruebas/instancia.py) |

- **P3.4** · Los controles por instancia son complementarios. No reproducen el lote histórico de 111 valoraciones.

## P4 · Qué se pierde al simplificar una regla jurídica

[Manuscrito](papers/P4.md) · [PDF](papers/P4.pdf)

| Pregunta | Alcance | Material |
|---|---|---|
| [P4.1 · ¿Cómo saber si una simplificación cambia una decisión?](papers/P4.md#1-diseño-del-contraste) | Resultado finito | [Plan de identificación](plan/identificacion-v1.json) |
| [P4.2 · ¿Una votación unánime siempre cumple el quórum?](papers/P4.md#2-presencia-mayoría-y-fase-de-la-votación) | Resultado finito | [Recuento y testigos](conjeturas/resultado.json) |
| [P4.3 · ¿Un desempate vale igual con seis que con ocho integrantes presentes?](papers/P4.md#3-una-excepción-cambia-de-alcance) | Resultado finito | [El dato que falta en un empate](metodo/desempate.md) |
| [P4.4 · ¿Qué se pierde al borrar una vía o adelantar una fecha?](papers/P4.md#4-dos-vías-administrativas-y-dos-fechas) | Resultado finito | [Dos rutas y dos fechas](metodo/administracion.md) |
| [P4.5 · ¿Basta repetir un resultado para explicar qué lo produjo?](papers/P4.md#5-repetibilidad-y-estrés-del-programa) | Resultado finito | [Histograma de identificación](evidencia/identificacion.json) |
| [P4.6 · ¿Cómo puede otra persona impugnar un resultado?](papers/P4.md#6-discusión-y-criterio-de-refutación) | Protocolo | [Plan de identificación](plan/identificacion-v1.json) |

- **P4.3** · El navegador y los controles de Lean y Python estudian los modelos fijados. Interpretar el acto y la versión aplicables requiere revisión jurídica.
- **P4.4** · Se repiten las dos enumeraciones. Las 8.960 evaluaciones históricas del motor pertenecen a un ensayo distinto.
- **P4.5** · Se pueden repetir la identificación y el contraste de valoraciones. Los tiempos históricos son descriptivos.

## P5 · Cómo comparar una motivación judicial con una derivación formal

[Manuscrito](papers/P5.md) · [PDF](papers/P5.pdf)

| Pregunta | Alcance | Material |
|---|---|---|
| [P5.1 · ¿Una respuesta indistinguible de la humana es necesariamente mejor?](papers/P5.md#1-una-hipótesis-que-se-pueda-perder) | Protocolo | [Alcance del material público](evidencia/README.md) |
| [P5.2 · ¿Cómo evitar que el sistema vea el futuro de un caso?](papers/P5.md#2-reconstruir-el-expediente-a-su-tiempo) | Protocolo | [Vigencia y corte temporal](metodo/tiempo.md) |
| [P5.3 · ¿Quién revisa la prueba y quién juzga la calidad de las razones?](papers/P5.md#3-qué-recibe-cada-revisor) | Protocolo | [Dos fundamentos, un mismo fallo](metodo/identificacion.md) |
| [P5.4 · ¿Por qué no se dividen todas las coincidencias entre las mismas respuestas?](papers/P5.md#4-ensayo-del-flujo-de-evaluación) | Resultado finito | [Las doce comparaciones](metodo/ensayo.md) |
| [P5.5 · ¿No detectar una diferencia demuestra que nadie reconoce al autor?](papers/P5.md#5-podría-identificarse-el-origen) | Resultado finito | [Réplica de la calibración](metodo/calibracion.md) |
| [P5.6 · ¿Más familias compensan tener siempre los mismos pocos lectores?](papers/P5.md#6-por-qué-añadir-expedientes-puede-no-bastar) | Resultado finito | [Pérdida selectiva de respuestas](metodo/seleccion.md) |
| [P5.7 · ¿Qué falta antes de comparar el sistema con una motivación judicial?](papers/P5.md#7-condiciones-para-una-conclusión-defendible) | Protocolo | [Alcance del material público](evidencia/README.md) |

- **P5.4** · Reconstrucción de magnitudes a partir de hechos y referencias ficticios. La separación lógica del cálculo deja pendiente demostrar la custodia y el cegamiento.
- **P5.5** · Se repitieron el piloto y las 240.000 simulaciones del seguimiento en el proyecto. La réplica con custodia externa sigue pendiente.

## Repetir la comprobación

Con Python 3.11 o posterior, desde la raíz de la copia, ejecute `python -B pruebas/serie.py` para contrastar la guía con los dos índices, las secciones y las huellas. Para verificar los resultados use el [protocolo del laboratorio](PROGRAMA.md). Una huella comprueba la identidad de los bytes de la copia, sin certificar sus afirmaciones.
