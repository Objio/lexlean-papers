# ¿Qué tendría que cambiar para pasar de una prohibición a un permiso?

Una objeción refuta la prueba de un aviso. ¿Autoriza eso el envío que estaba prohibido? Solo si de las reglas admitidas se deriva un permiso. En este ejemplo, la desaparición del aviso deja sin fundamento tanto la prohibición como el permiso.

**[Abrir el taller](https://objio.github.io/lexlean-papers/#casos)** · [Entrada](../ejemplos/derivacion/solicitud.json) · [Demostración](../ejemplos/derivacion/instancia.lean) · [Resultado](../ejemplos/derivacion/resultado.json)

## 1. Qué se toma como dado

El expediente es ficticio. La parte A aporta E1, la B objeta con E2 y la C aporta E3 y E4. La valoración declarada acoge E1 y E3, explica el rechazo de E2 y considera que E4 refuta la excepción. E5 se refiere a una entrega distinta y sigue pendiente. El cálculo conserva ese dato abierto. La demostración cubre solamente el envío.

Sean A el aviso probado y X la excepción probada. La regla R1 permite el envío cuando A. La regla R2 lo prohíbe cuando se cumple A y se refuta X. Si ambas se activan, se da prioridad a R2 bajo una relación expresamente revisada en los dos sentidos. La comparación exige igual jurisdicción, versión del marco aplicable, acto, sujeto, fecha y proposición. Las dos fuentes pueden tener ediciones propias.

| Aviso | Excepción | R1 antes de resolver | R2 antes de resolver | Resultado | Inversiones |
|---|---|---|---|---|---|
| Probado | Refutada | Activa | Activa | Prohibición por prioridad | 0 |
| Refutado | Refutada | Inactiva | Inactiva | Sin efecto derivado | 1 |
| Probado | Probada | Activa | Exceptuada | Permiso | 1 |
| Refutado | Probada | Inactiva | Exceptuada | Sin efecto derivado | 2 |

El mínimo cuenta hechos distintos que cambian de valoración. El aviso interviene dos veces y se cuenta una sola. Si el objetivo es conseguir el permiso, la segunda fila fracasa y la tercera sirve. Si se retira el vínculo de prioridad, la primera fila pasa a conflicto. Retirar ese vínculo cambia el modelo y queda fuera de las inversiones de hechos.

## 2. Dos preguntas sobre los mínimos

El **mínimo de efecto** busca una salida distinta entre permiso, prohibición y ausencia de efecto. El conflicto y la ausencia de una regla activa dejan ambos la salida suspendida. El **mínimo por estado** pregunta también si se puede pasar de una de esas dos causas a la otra.

El conjunto de hipótesis invierte cada valoración binaria aprobada. Con n hechos distintos se examinan las 2ⁿ combinaciones, incluida la original. Solo se consideran de uno a cuatro hechos. El cero indica un estado ya alcanzado. Un valor nulo indica que ningún subconjunto autorizado lo alcanza. El modelo carece de una teoría sobre la factibilidad material, dependencia causal o coste de conseguir los elementos de prueba.

## 3. Qué acepta el comprobador

1. Verifica que la plantilla reproduce el [núcleo](../formal/Nucleo.lean) y el [motor de activación](../formal/Activacion.lean). La huella identifica la edición de la plantilla.
2. El generador requiere dos lecturas explícitamente opuestas con premisas determinadas. Exige seis controles de revisión de cada regla y un fundamento. Una prioridad requiere documento, página, pasaje, identificación del par y los dos sentidos de la relación. Si no se declaró prioridad, el choque sigue abierto. La ausencia de una relación inversa no equivale a su negación.
3. La [función JavaScript](../docs/derivacion.mjs) recorre las hipótesis y conserva también el estado de cada regla. El buscador de mínimos y la enumeración completa comparten el motor de expedientes. Para contrastarlo se emplea además un cálculo booleano separado en las pruebas.
4. El generador reemplaza el texto libre con símbolos. Conserva la igualdad de la clave, la diferencia entre R1 y R2, los índices de los hechos y los estados de las premisas del modelo. La huella del JSON canónico identifica la entrada que se ha de cotejar. Solo la regeneración vincula la abstracción con esos datos. El núcleo de Lean carece de acceso al documento original.
5. El comprobador **regenera** el archivo, coteja sus bytes si se aportó una copia y ejecuta únicamente el texto regenerado. Comprueba también el informe de dependencias de cada proposición. La vista web mantiene la etiqueta de verificación pendiente.

## 4. Cómo repetirlo

Use una copia de esta revisión, Python 3.11 o posterior, Node.js 24 y Lean 4.24.0. El segundo entorno probado utiliza Lean 4.37.1. Ejecute desde la raíz.

```sh
python comprobar_caso.py ejemplos/derivacion/solicitud.json --cotejar ejemplos/derivacion/instancia.lean
node --test pruebas/derivacion.test.mjs
python pruebas/instancia.py lean
```

En el taller, abra el caso de ejemplo y elija **Preparar derivación en Lean**. Seleccione una fila para leer qué impidió aplicar una regla. Descargue la solicitud y el archivo Lean. Si los guardó en la raíz del repositorio, ejecute la orden siguiente.

```sh
python comprobar_caso.py solicitud.json --cotejar instancia.lean
```

Compare el identificador devuelto con el de su pantalla. El archivo JSON puede incluir datos introducidos por quien lo preparó. Disponga solo de ejemplos sintéticos o de información pública autorizada.

## 5. Qué puede refutarse

En el ejemplo inicial, trece proposiciones comprueban la salida, las activaciones, la prioridad, los mínimos, las alternativas y los estados imposibles dentro de las hipótesis. El contraste de cinco expedientes distintos reúne 30 filas y 60 proposiciones generadas. Cada expediente aporta varias instancias de los mismos esquemas de prueba. Los recuentos miden ejecuciones de control.

Las siete alteraciones del [ensayo](../pruebas/instancia.py) cambian el resultado inicial, la dirección de una valoración, una cota, una alternativa, un objetivo, una activación y la prioridad. En cada caso se exige que Lean rechace el objetivo por resultar falso. La comparación con el [oráculo booleano](../pruebas/derivacion.test.mjs) cubre 936 configuraciones y 7.212 valoraciones en dos o tres hechos, con cada hecho presente en al menos una regla. El código de contraste pertenece al mismo proyecto. La revisión científica externa queda abierta.

En las instancias estudiadas, Lean 4.24.0 comunica una lista vacía de axiomas para cada proposición de la instancia. La edición 4.37.1 puede declarar `propext` y `Classical.choice`. El comprobador acepta en esta segunda edición la lista vacía o ese par exacto. Rechaza omisiones, mensajes extra, dependencias desconocidas y `sorryAx`. Este control de instancias tiene un alcance distinto del inventario de dependencias del resto de los módulos.

Un contraejemplo válido consistiría en aportar una solicitud aceptada cuya tabla contenga un paso incompatible con las reglas expresadas, una combinación más barata para la misma meta o una discrepancia entre el archivo regenerado y el difundido con la misma entrada y revisión. Un desacuerdo sobre la admisión de E2 necesita un análisis probatorio separado. La aceptación de la implicación en Lean no confiere autoridad a quien fijó sus premisas.
