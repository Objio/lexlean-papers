# ¿Qué significa que el sistema coincida diez veces?

[Artículo V, sección 4](../papers/P5.md#4-ensayo-del-flujo-de-evaluación) · [Entradas sintéticas](../pruebas/ensayo/datos_sinteticos.json) · [Código de contraste](../pruebas/ensayo/control_ensayo.py) · [Controles](../pruebas/ensayo/test_ensayo.py)

Dos controversias inventadas, tres instancias y dos cuestiones por instancia dan doce oportunidades de responder. La tabla muestra toda la reconstrucción. La referencia es ficticia. Las actuaciones de las tres etapas conservan sus hechos de entrada.

| Cadena | Etapa | Cuestión | Respuesta | Referencia |
|---|---|---|---|---|
| A | Primera | Admisibilidad | Sí | Sí |
| A | Primera | Fondo | Sí | Sí |
| A | Apelación | Admisibilidad del recurso | Sí | Sí |
| A | Apelación | Confirmación | Sí | Sí |
| A | Casación | Admisibilidad del recurso | Sí | Sí |
| A | Casación | Error de derecho | No | No |
| B | Primera | Admisibilidad | Sí | Sí |
| B | Primera | Fondo | Se abstiene | Sí |
| B | Apelación | Admisibilidad del recurso | Sí | Sí |
| B | Apelación | Confirmación | Sí | No |
| B | Casación | Admisibilidad del recurso | Sí | Sí |
| B | Casación | Error de derecho | No | No |

El ejemplo B separa dos dificultades. La pregunta sobre el fondo queda abierta porque se desconoce una premisa sobre el pago. En apelación el modelo sí contesta a la pregunta sobre la confirmación y discrepa de la referencia. Ambos resultados se conservan.

- La cobertura pregunta a cuántas de las doce cuestiones se respondió. Son once.
- La coincidencia condicional pregunta cuántas de esas once respuestas coincidieron con la referencia. Son diez.
- La coincidencia total pregunta en cuántas de las doce ocasiones hubo una respuesta coincidente. Son diez.

La coincidencia total equivale al producto de cobertura por coincidencia condicional cuando existen respuestas. Si no se responde a nada, la coincidencia condicional queda sin definir. No se convierte en cero ni en éxito.

## Un contrafactual que no debe entrar en la puntuación

En A se cambia solo el indicador de pago probado. La respuesta de fondo pasa de sí a no. Este escenario hipotético no sustituye la primera instancia que dio origen al recurso ni añade una decimotercera observación. En un estudio real habría que conservar qué documentos, actuaciones y resoluciones ya estaban disponibles en cada fecha.

La prueba separa la formación de las predicciones del cotejo con la referencia. Cambiar una referencia modifica el indicador de coincidencia y deja invariables las predicciones. Introducir una clave de casación en los hechos de primera instancia detiene la comprobación. Eso comprueba el contrato sintético. Un campo correcto todavía podría contener información futura o una descripción influida por el desenlace.

## Repetición y alcance

```sh
python -B pruebas/ensayo/control_ensayo.py --paper papers/P5.md
python -B -m unittest discover -s pruebas/ensayo
```

Se transcribieron valores abstractos del ejercicio histórico para escribir un segundo cálculo con la biblioteca estándar de Python. Esta reconstrucción no recupera los sobres históricos. El mismo controlador conoce las referencias. No hay custodia independiente ni evaluación ciega de personas.

Las reglas de este ensayo de flujo usan solo los hechos declarados de su propia etapa. El ejemplo no comprueba si un sistema puede reconstruir la trayectoria de un expediente real. Si alguna condición es desconocida, se reserva la respuesta aunque falle otra condición. En la conjunción trivalente del artículo III, una condición falsa basta para que la conjunción con otra desconocida sea falsa. Las doce preguntas no distinguen ambas convenciones. Una prueba dirigida sí lo hace. Un estudio de desempeño tendría que fijar previamente la convención y la justificación de su uso.
