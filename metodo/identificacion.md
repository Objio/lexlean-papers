# El mismo fallo, dos fundamentos

Dos evaluadores concuerdan en **todos** los escenarios del ejemplo. Uno exige un requisito adicional para el permiso. Si solo se observa la decisión final, se pierde esa diferencia.

[Protocolo anterior al recuento ampliado](https://github.com/Objio/lexlean-papers/blob/a1bc070e5fbaa0a6a6307de53664d439028151a2/plan/identificacion-v1.json) · [Ocho teoremas](../formal/Identificacion.lean) · [Recuentos](../evidencia/identificacion.json) · [Pruebas](../pruebas/identificacion.py)

## La situación que deja una huella

La pregunta es si se permite enviar. A significa aviso acreditado y X excepción acreditada. En el ejemplo todos los hechos están determinados. Un valor falso significa que se refutó esa proposición. Los vacíos de información se excluyen del cálculo binario.

| Regla | Modelo de referencia | Lectura modificada |
|---|---|---|
| Permiso | Se activa con A | Se activa con A y X |
| Prohibición | Se activa con A y la refutación de X | Idéntica |
| Prelación | La prohibición prevalece en caso de oposición | Idéntica |

Cuando el aviso se ha probado y la excepción se ha refutado, el permiso original **se activa y queda desplazado**. En la lectura modificada el permiso **nunca se activa**. La prohibición se activa en ambas. Con las otras tres combinaciones de hechos, ambos permisos tienen idéntico estado.

El expediente de referencia determina cuál versión es fiel. Sin él, la tabla de decisiones deja abierta la pregunta. Retirar la preferencia en un ensayo permite localizar el desacuerdo, pero no decide cuál interpretación tiene autoridad.

## Qué se ha demostrado

| Predicción | Evidencia | Límite |
|---|---|---|
| H1 · Igualdad bajo prioridad | `igualConPrioridad` caracteriza la igualdad mediante la activación de ambas prohibiciones y, fuera de ellas, de los permisos | Dos activaciones binarias y prioridad de la segunda |
| H2 · Ausencia de preferencia | `sinPrioridad` recupera los indicadores. `reconstruirConDobleLectura` compara dos órdenes hipotéticos | Se distingue conflicto de ausencia de efecto |
| H3 · Tamaño de las clases | [Enumeración directa](../conjeturas/identificacion.py), derivación combinatoria y verificación independiente del histograma por fórmula | Se ensayan entre cero y tres hechos. La fórmula general se justifica en prosa |
| H4 · Distancia a una meta | `mismaDistancia` conserva el predicado de mínimo ante igualdad puntual de las funciones | Las intervenciones y su coste son los mismos. La meta podría ser inalcanzable |
| H5 · Caso del aviso | `siempreIguales`, `distintoFundamento`, `unaFilaDistinta` y `retirarPreferencia` | Cuatro filas y dos modelos. La comparación con y sin preferencia cambia el marco |

## Recuento por dos caminos

Para n hechos binarios hay m = 2^n filas. Sin restricciones sobre las funciones de activación, cada una de las dos reglas puede estar activa o inactiva en cada fila. Hay 4^m pares ordenados de funciones. Con prioridad fija de la prohibición, las tres salidas son prohibición, permiso y ausencia de efecto.

1. Una tabla de salidas con k prohibiciones deja indeterminado el estado de k permisos. Hay 2^k pares detrás de esa tabla.
2. Para contar tablas de ese tamaño se eligen k posiciones de las m para la prohibición y se asigna permiso o falta de efecto en cada fila restante. El número de tablas es C(m,k) por 2^(m-k).
3. La suma de los tamaños de clase recupera 4^m. El número de clases es 3^m. La suma de los cuadrados de los tamaños es 6^m porque cada fila aporta un factor 4 + 1 + 1.
4. Al descontar los pares idénticos y dividir por dos se obtienen (6^m − 4^m) / 2 parejas no ordenadas de modelos distintos que resultan indistinguibles.

| Hechos | Filas | Pares de funciones | Tablas con prioridad | Tablas sin preferencia | Parejas distintas con la misma salida bajo prioridad |
|---|---|---|---|---|---|
| 0 | 1 | 4 | 3 | 4 | 1 |
| 1 | 2 | 16 | 9 | 16 | 10 |
| 2 | 4 | 256 | 81 | 256 | 520 |
| 3 | 8 | 65.536 | 6.561 | 65.536 | 807.040 |

El caso de cero hechos contiene una fila y sirve de control. Las 807.040 parejas se eligen entre 65.536 modelos. Cada modelo contiene dos funciones. Los modelos son objetos matemáticos, no resoluciones judiciales. Una tasa de error de un sistema real exigiría una muestra y una referencia externas.

## Reproducción fuera de línea

Desde una copia de la revisión, con Python, Node 24 y Lean 4.24.0 o 4.37.1, ejecute estas órdenes.

```sh
python -B conjeturas/identificacion.py
python -B pruebas/identificacion.py lean
```

La primera orden reconstruye el recuento y las huellas de cuatro solicitudes. La segunda compara las cifras con el archivo publicado, comprueba el histograma, somete las ocho proposiciones a Lean y verifica que cuatro enunciados falsos fallen por su valor de verdad. También genera las dos lecturas del [expediente](derivacion.md) con y sin preferencia, regenera el código de cada una y comprueba las cuatro derivaciones.

El ensayo conserva la revisión que fijó las hipótesis. El ejemplo motivó la predicción antes de la enumeración, por lo que no se presenta como hallazgo de una muestra reservada. El primer intento de compilar la demostración usó un identificador reservado de Lean. La corrección cambió el nombre del parámetro sin alterar la pregunta ni los recuentos.

### Qué garantiza el núcleo de Lean

Al consultar las dependencias de cada uno de los ocho enunciados de [Identificacion.lean](../formal/Identificacion.lean), Lean 4.24.0 y 4.37.1 informan que los ocho se demostraron sin dependencias axiomáticas. El control [comprueba esa condición](../pruebas/identificacion.py) y rechaza cuatro conclusiones falsas. El cambio de implementación que permitió obtener el mismo informe en ambas versiones hizo explícitos los casos de resolución. El resultado se limita a estos enunciados. Otros módulos del proyecto admiten dependencias estándar de Lean y los supuestos jurídicos conservan su carácter revisable.

## Consecuencia para el estudio doctoral

Una comparación con un juez o una IA debe conservar el resultado previo de cada regla, el motivo de su exclusión o desplazamiento y la evidencia de la que depende. Un verificador de resultados sin esos datos podría dar la misma puntuación a dos explicaciones incompatibles. La sección 3 del [artículo V](../papers/P5.md) propone medir la capacidad de detectar esa diferencia. Sigue pendiente el ensayo con lectores y expedientes autorizados.
