# LEXLEAN RD

**¿Puede una máquina comprobar la conclusión jurídica que propone una IA?**

Si una regla exige *al menos cinco votos*, una respuesta que exige *más de cinco* solo se delata cuando hay exactamente cinco. Citar el artículo correcto no basta para descubrir el error. Una representación formal permite buscar el caso que diferencia las dos lecturas.

Investigamos un compilador que reciba normas en PDF, conserve su edición y su página, y las transforme en reglas revisables en **LexLeanRD**. La meta es poder seguir una conclusión hasta los hechos y las normas de las que depende. Ante un conflicto, el sistema debe identificar las reglas afectadas y explicar qué impide seguir.

**[Abrir el laboratorio en el navegador](https://objio.github.io/lexlean-papers/)** · [Protocolo y pruebas](PROGRAMA.md) · [Evidencia de la lectura de la Constitución](evidencia/recorrido-01.md)

## Tres recorridos para empezar

- [Probar un caso](https://objio.github.io/lexlean-papers/#casos). Abra el caso ficticio de tres partes. Elija una regla en el mapa para ver qué pruebas y excepciones la activan. Pulse **Buscar cambios mínimos** y compare las dos alternativas. En **Preparar derivación en Lean** puede recorrer las cuatro filas, descargar el expediente de prueba y [comprobar el resultado](metodo/derivacion.md).
- [Leer un PDF](https://objio.github.io/lexlean-papers/#pdf). Pruebe el extracto del artículo 69.10. Para repetir el control con el documento completo, siga los [pasos del ensayo](evidencia/recorrido-01.md). El análisis se realiza en el navegador. Trabaje con datos públicos o sintéticos. La exportación incluye los textos seleccionados.
- [Examinar la cadena de pruebas](https://objio.github.io/lexlean-papers/#recorrido). Combine respaldo y refutación, compare las fechas y ensaye un fallo en una etapa. El ejercicio conserva el recibo publicado. [Explore también los contraejemplos del quórum](https://objio.github.io/lexlean-papers/#voto).

## Propuesta doctoral

[Leer el documento de discusión en PDF](LEXLEAN-RD-Whitepaper.pdf) · [Autoría y colaboración](AUTORIA.md) · [Guía por sección para personas y agentes](metodo/guia.json)

La propuesta estudia cuánto cuesta producir una regla revisada y reutilizarla con seguridad. Plantea una evaluación ciega de errores, cobertura, tiempo y coste, y explica cómo se podrían agrupar los cinco manuscritos para un compendio de tres capítulos. Está pendiente de valoración académica.

## Cinco artículos de trabajo

| Estudio | Leer en el navegador | PDF | Vídeo narrado | Texto |
|---|---|---|---|---|
| P1 | [¿Qué puede demostrar una máquina sobre el derecho?](papers/P1.md) | [PDF](papers/P1.pdf) | [50 s](docs/videos/P1.mp4) | [Guion](docs/videos/P1.md) |
| P2 | [Del documento a una regla que pueda discutirse](papers/P2.md) | [PDF](papers/P2.pdf) | [50 s](docs/videos/P2.mp4) | [Guion](docs/videos/P2.md) |
| P3 | [Qué conserva un compilador jurídico](papers/P3.md) | [PDF](papers/P3.pdf) | [50 s](docs/videos/P3.mp4) | [Guion](docs/videos/P3.md) |
| P4 | [Qué se pierde al simplificar una regla jurídica](papers/P4.md) | [PDF](papers/P4.pdf) | [50 s](docs/videos/P4.mp4) | [Guion](docs/videos/P4.md) |
| P5 | [Cómo comparar una motivación judicial con una derivación formal](papers/P5.md) | [PDF](papers/P5.pdf) | [50 s](docs/videos/P5.mp4) | [Guion](docs/videos/P5.md) |

Cada vídeo presenta una pregunta, un método y el límite de lo que se puede concluir. Incluye voz sintética en español dominicano, música original y [subtítulos en formato VTT](docs/videos/).

[Consultar la evidencia y repetir las pruebas en Lean](evidencia/README.md)

## Qué tendría que cambiar para llegar a otra conclusión

El [ejercicio de tres partes](metodo/expedientes.md) empieza con una prohibición condicional. Refutar el aviso hace que el modelo se abstenga. Probar la excepción activa un permiso. Ambos cambios son mínimos, pero dejan resultados distintos. El [código generado](ejemplos/derivacion/instancia.lean) y el [recibo de sus trece proposiciones](ejemplos/derivacion/resultado.json) permiten comprobar el ejemplo. La [prueba temporal](metodo/tiempo.md) permite investigar si dos ediciones se contradicen o se suceden.

## La idea del «juez de IAs»

Una IA generativa con recuperación de documentos (RAG) puede localizar textos y proponer un argumento. Una segunda capa puede verificar si el argumento se sigue de las premisas que se admitieron. En matemáticas, [AlphaProof usó Lean](https://deepmind.google/blog/ai-solves-imo-problems-at-silver-medal-level/) para trabajar con enunciados formalizados. Aquí existe una dificultad adicional. La elección de edición, vigencia, significado y hechos también puede estar en disputa.

Dos reglas bien formadas pueden dar respuestas incompatibles. El compilador debe distinguir el error de estructura, el conflicto entre efectos y la insuficiencia de datos. La hipótesis es que este control mejora la revisión jurídica. Sigue pendiente medirla con lectores independientes.

**Estado de la serie** · Borradores científicos con asistencia de IA, sujetos a revisión humana y sin evaluación externa por pares. Los experimentos controlados no acreditan validez jurídica, superioridad frente a jueces ni autorización para decidir casos. Esta es la edición pública de investigación de LEXLEAN RD.
