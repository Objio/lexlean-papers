# Qué se repitió en el estudio administrativo

[Artículo IV, sección 4](../papers/P4.md#4-dos-vías-administrativas-y-dos-fechas) · [Código](../conjeturas/administracion.py) · [Datos agregados](../evidencia/administracion.json) · [Pruebas](../conjeturas/test_administracion.py)

Supongamos que falta la notificación necesaria en una vía. ¿Podemos cerrar el expediente? Hace falta examinar también si se activa una segunda vía. Su disparador abre otra pregunta sobre la competencia y las condiciones del acto posterior.

## Dos rutas

Cuatro clases de delegación y ocho hechos binarios producen 1.024 perfiles. De ellos 256 son de firma y 768 se examinan como supuestos de competencia. En este modelo, para la primera vía se ensayan asunto concreto, acto expreso, motivación, notificación y, en las clases en que se exige, el pacto. Para la segunda vía se consideran por separado los tres disparadores estudiados. Las premisas y referencias del bloque normativo figuran en el artículo.

La vía de avocación se activa en 32 perfiles, la alternativa en 448 y las dos en 14. La unión suma 466. Usar únicamente la primera pierde 434 perfiles. Si se fija la notificación en falso, se cierran las 384 posibles avocaciones y siguen activas 224 alternativas. Entre los 96 perfiles de competencia sin disparadores, retirar la vía alternativa no cambia ningún resultado.

Se contrastan dos expresiones del cálculo, una con condiciones directas y otra con máscaras de bits. Para una casilla desconocida se comparan las respuestas que darían las dos formas de completarla. Si difieren se conserva la indeterminación. Coincidieron las 4.096 evaluaciones de predicados completos y los 4.096 perfiles con un hecho desconocido. Las unidades difieren aunque los denominadores tengan el mismo valor.

## Dos fechas

El segundo cálculo cruza cuatro períodos, seis etapas, tres estados de ámbito, tres lecturas y tres valores de un requisito adicional. Un cálculo condicional y una tabla de referencia coinciden en los 648 perfiles. No se emite decisión determinada en los 486 casos fuera del ámbito o con ámbito o fecha desconocidos. Hay dos contrastes de cuatro discrepancias sobre seis etapas. Uno adelanta la eficacia al intervalo previo. El otro prolonga una interpretación anterior más allá de esa fecha.

El resultado de la ruta y el del requisito adicional deben conservarse. Entre 15 perfiles afirmativos de la ruta nueva, cinco contienen otra condición falsa. Una inferencia que pasara de «ruta abierta» a «se cumplen todos los requisitos» perdería esos cinco contraejemplos.

## Qué puede refutarse

Desde la raíz, con Python 3.11 o posterior, ejecute lo siguiente.

```sh
python -B conjeturas/administracion.py
python -B -m unittest discover -s conjeturas -p "test_administracion.py"
```

Cambiar una condición o un agregado puede refutar la coincidencia con el registro. Refutar la interpretación requiere revisar las normas en su contexto con independencia del cálculo.

Las **8.960 evaluaciones históricas** se refieren a otro ensayo del evaluador sobre 768 perfiles completos y 3.072 parciales. El registro las identifica bajo `not_reproduced` para que no se sumen al contraste actual. Esta reconstrucción interna se escribió por separado con conocimiento de los resultados anteriores. El código usa datos sintéticos y categorías de tiempo. La vigencia en un expediente concreto queda por determinar.
