# El resultado incómodo del artículo V

Si quien lee realmente acierta la mitad de las veces, ¿con qué frecuencia lograríamos demostrar que el acierto está suficientemente cerca de la mitad? En el escenario con mayor variación entre lectores, el criterio ajustado solo lo consigue en **730 de 20.000 estudios simulados**. La precisión del verificador formal y la potencia de este experimento son cuestiones distintas.

[Artículo V, sección 5](../papers/P5.md#5-podría-identificarse-el-origen) · [Plan interno](../papers/serie/potencia/plan_calibracion_p5_v1.json) · [Ajuste](../papers/serie/potencia/training_p5.json) · [Validación](../papers/serie/potencia/validation_p5.json)

## Tres ejecuciones que conviene distinguir

| Ejercicio | Unidad | Qué se volvió a calcular | Qué se observó |
|---|---|---|---|
| Piloto | Tres probabilidades por 3.000 réplicas | Misma semilla inicial en cada probabilidad | 160, 1.393 y 188 declaraciones de equivalencia. En 0,60 la tasa es 6,27 %. |
| Ajuste | Tres escenarios por dos fronteras por 10.000 réplicas | Seis estadísticas de orden y su máximo | Crítico 1,9547584218976588 |
| Validación | Tres escenarios por tres probabilidades por 20.000 réplicas | Seis fronteras y tres valores centrales | Las seis cotas superiores cumplen el umbral fijado. Ninguna potencia central alcanza 90 %. |

El piloto exploratorio usó la misma semilla al variar la probabilidad. Su intervalo de Wilson para 188 de 3.000 es individual. En el seguimiento se fijó una semilla por celda, con seis de ajuste y nueve de validación. Los intervalos de control son unilaterales exactos con nivel de error 0,05 dividido entre seis. El error se controla aquí respecto del criterio y los puntos simulados. El ajuste y la validación se hicieron con escenarios sintéticos del mismo generador.

| Escenario | Tasa en el centro con crítico ajustado | Mayor cota superior entre las dos fronteras |
|---|---:|---:|
| Base | 27,15 % | 2,9292 % |
| Mayor variación entre lectores | 3,65 % | 1,0076 % |
| Pérdida independiente del 10 % | 27,25 % | 3,0603 % |

Un criterio más exigente puede reducir la frecuencia de declaraciones equivocadas en las fronteras y dejar sin una respuesta útil al estudio en el centro. Un resultado inconcluso con este diseño sería compatible con una potencia muy baja. La [tabla de planificación](../evidencia/potencia/ejemplo_analitico.csv) explora cómo influye el número de personas que leen cuando muchas respuestas provienen del mismo lector. Los cruces analíticos en 42 y 175 familias suponen 48 lectores, pérdida independiente del 5 % y varianza conocida. La nueva prueba con varianza estimada y posibles pérdidas informativas necesita su propia validación.

## Cómo intentar refutar los números

Desde la raíz, con Python 3.11 o posterior, la comprobación rápida usa la biblioteca estándar.

```sh
python -B pruebas/calibracion.py
python -B -m unittest discover -s pruebas/estadistica
python -B pruebas/estadistica/control_p5.py --paper papers/P5.md --tabla evidencia/potencia/ejemplo_analitico.csv
```

El [primer control](../pruebas/calibracion.py) verifica huellas, parámetros, separación de semillas, conteos y siete alteraciones deliberadas. Un [segundo cálculo](../pruebas/estadistica/control_p5.py) recupera del manuscrito el piloto, invierte la cola binomial para las seis cotas y contrasta 144 filas de planificación sin importar el simulador. El [cotejo de agregados](../pruebas/estadistica/agregados_p5.py) compara los resultados de entrenamiento y validación, incluidos los numeradores y denominadores de 45 métricas. Se ensayan también alteraciones del intervalo impreso, del centro y de los datos numéricos.

Para reconstruir las simulaciones se usaron Python 3.13.11 y NumPy 2.2.6 en CPU. En un entorno de esas versiones ejecute las siguientes órdenes.

```sh
python -B pruebas/piloto.py
python -B pruebas/calibracion.py --completo
```

El [piloto](../pruebas/piloto.py) coincide en todos los campos con los [tres objetos iniciales](../papers/serie/potencia/curva.json). La segunda orden ejecuta 18 pruebas, regenera el ajuste en una carpeta temporal y utiliza esa nueva salida al reconstruir la validación. Los archivos de referencia se conservan. La comparación byte por byte tras 240.000 réplicas dio las siguientes huellas SHA-256.

| Resultado | SHA-256 |
|---|---|
| Ajuste | `f353c08b48ed42709c5f97db173bff43ab4ed81dbb94984e274cc97e8f10412d` |
| Validación | `b2c8f88d641cdfe7c9c070f5d63be0fe085c3f408e8acd2e780d8b0cfe2c340e` |

Las huellas identifican los archivos. El orden de incorporación en el historial interno y las fechas consignadas en un plan no acreditan por sí solos custodia externa, independencia de quien eligió el método o ausencia de análisis anteriores. Las dos implementaciones se prepararon dentro del mismo proyecto. Sigue pendiente una réplica externa. Ningún lector humano participó en estas simulaciones.
