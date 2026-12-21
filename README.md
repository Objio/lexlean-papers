# LEXLEAN RD

**Dos actas dicen «tres votos a favor y tres en contra». ¿Puede la misma regla dar dos respuestas distintas?**

Sí, si la regla usa el voto de quien preside para deshacer el empate. Intercambie ese voto con otro y observe qué ocurre. En el modelo de ocho integrantes del artículo IV, ocultar ese único dato obliga a cualquier programa determinista que responda siempre a cometer al menos **280 errores entre 8.748 perfiles** bajo la lectura amplia. La cuenta se puede reconstruir [a mano y con Lean](metodo/desempate.md).

**[Experimentar con el empate](https://objio.github.io/lexlean-papers/#desempate)** · [Comparar dos razonamientos](https://objio.github.io/lexlean-papers/#biblioteca) · [Buscar en las 31 secciones](INDICE.md)

Investigamos cómo convertir normas en PDF y expedientes con pruebas de varias partes en reglas y premisas que un lector pueda revisar. El compilador debe conservar la edición y la página, exhibir las condiciones de activación y mostrar qué norma tiene prioridad en el supuesto modelado. Cuando falta un dato o hay conflicto, interesa identificar exactamente qué impide derivar la conclusión.

## Cinco artículos de trabajo · Edición 2

| Estudio | Leer | Descargar | Punto de partida |
|---|---|---|---|
| P1 | [¿Qué puede demostrar una máquina sobre el derecho?](papers/P1.md) | [PDF](papers/P1.pdf) | [Qué aportan los trabajos anteriores](evidencia/literatura/rubrica.md) |
| P2 | [Del documento a una regla que pueda discutirse](papers/P2.md) | [PDF](papers/P2.pdf) | [Del PDF a la página citada](evidencia/recorrido-01.md) |
| P3 | [Qué conserva un compilador jurídico](papers/P3.md) | [PDF](papers/P3.pdf) | [Dos reglas, el mismo fallo](metodo/identificacion.md) |
| P4 | [Qué se pierde al simplificar una regla jurídica](papers/P4.md) | [PDF](papers/P4.pdf) | [El coste de un dato ausente](metodo/desempate.md) |
| P5 | [Cómo comparar una motivación judicial con una derivación formal](papers/P5.md) | [PDF](papers/P5.pdf) | [Por qué rechazamos un diseño potente](metodo/seleccion.md) |

**Un resultado que nos obligó a descartar un diseño.** Dos paneles simulados perdieron cerca del 10 % de sus lecturas. Cuando cambiamos qué respuestas se perdían, las declaraciones de equivalencia en una frontera pasaron de 481 a 1.047 sobre los mismos 20.000 experimentos. El [artículo V](papers/P5.md#6-por-qué-añadir-expedientes-puede-no-bastar) explica por qué una prueba potente aún puede inducir a error.

Las cinco investigaciones se pueden recorrer por [pregunta, ejemplo, premisas y límite](https://objio.github.io/lexlean-papers/#biblioteca). El [índice en JSON](docs/conocimiento.json) conserva el camino hasta cada prueba y las huellas de los archivos para lectores automáticos. [Autoría y contribuciones](AUTORIA.md) · [Programa de verificación](PROGRAMA.md) · [Qué puede reproducirse](evidencia/README.md)

## Del documento a una conclusión

- [¿De qué norma salió esta prueba?](metodo/procedencia.md) Los objetivos de cálculo de 240 declaraciones forman solo 66 grupos distintos. Un registro que conserva el perfil y las premisas aportadas permite distinguir las 240 entradas de este catálogo. Cambie una premisa en el [lector](https://objio.github.io/lexlean-papers/#pdf), descargue la declaración y compruébela en Lean.
- [Probar un caso](https://objio.github.io/lexlean-papers/#casos). Abra el caso ficticio de tres partes. Elija una regla en el mapa para ver qué pruebas y excepciones la activan. Pulse **Buscar cambios mínimos** y compare las dos alternativas. En **Preparar derivación en Lean** puede recorrer las cuatro filas, descargar el expediente de prueba y [comprobar el resultado](metodo/derivacion.md).
- [Leer un PDF](https://objio.github.io/lexlean-papers/#pdf). Pruebe el extracto del artículo 69.10. Para repetir el control con el documento completo, siga los [pasos del ensayo](evidencia/recorrido-01.md). En **Disposiciones**, abra DT02 y compruebe [qué pasa cuando tres numerales comparten el literal d)](metodo/disposiciones.md). El análisis se realiza en el navegador. Trabaje con datos públicos o sintéticos. La exportación incluye los textos seleccionados.
- [Examinar la cadena de pruebas](https://objio.github.io/lexlean-papers/#recorrido). Combine respaldo y refutación, compare las fechas y ensaye un fallo en una etapa. El ejercicio conserva el recibo publicado. [Explore también los contraejemplos del quórum](https://objio.github.io/lexlean-papers/#voto).

## Propuesta doctoral

[Leer el documento de discusión en PDF](LEXLEAN-RD-Whitepaper.pdf) · [Autoría y colaboración](AUTORIA.md) · [Guía por sección para personas y agentes](metodo/guia.json)

La propuesta estudia cuánto cuesta producir una regla revisada y reutilizarla con seguridad. Plantea una evaluación ciega de errores, cobertura, tiempo y coste, y explica cómo se podrían agrupar los cinco manuscritos para un compendio de tres capítulos. Está pendiente de valoración académica.

## Qué tendría que cambiar para llegar a otra conclusión

El [ejercicio de tres partes](metodo/expedientes.md) empieza con una prohibición condicional. Refutar el aviso deja el caso sin efecto derivado. Probar la excepción activa un permiso. Ambos cambios son mínimos, pero dejan resultados distintos. El [código generado](ejemplos/derivacion/instancia.lean) y el [recibo de sus trece proposiciones](ejemplos/derivacion/resultado.json) permiten comprobar el ejemplo. La [prueba temporal](metodo/tiempo.md) permite investigar si dos ediciones se contradicen o se suceden.

## La idea del «juez de IAs»

Una IA generativa con recuperación de documentos (RAG) puede localizar textos y proponer un argumento. Una segunda capa puede verificar si el argumento se sigue de las premisas que se admitieron. En matemáticas, [AlphaProof usó Lean](https://deepmind.google/blog/ai-solves-imo-problems-at-silver-medal-level/) para trabajar con enunciados formalizados. Aquí existe una dificultad adicional. La elección de edición, vigencia, significado y hechos también puede estar en disputa.

Dos reglas bien formadas pueden dar respuestas incompatibles. El compilador debe distinguir el error de estructura, el conflicto entre efectos y la insuficiencia de datos. La hipótesis es que este control mejora la revisión jurídica. Sigue pendiente medirla con lectores independientes.

**Estado de la serie** · Borradores científicos con asistencia de IA, sujetos a revisión humana y sin evaluación externa por pares. Los experimentos controlados no acreditan validez jurídica, superioridad frente a jueces ni autorización para decidir casos. Esta es la edición pública de investigación de LEXLEAN RD.
