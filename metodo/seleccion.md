# Por qué descartamos un diseño que alcanzaba la potencia buscada

[Artículo V, sección 6](../papers/P5.md#6-por-qué-añadir-expedientes-puede-no-bastar) · [Plan fijado](../papers/serie/potencia/plan_candidato.json) · [Programa](../papers/serie/potencia/candidato.py) · [Agregados](../papers/serie/potencia/resultado_candidato.json)

Pensemos en dos paneles con casi un 10 % de respuestas ausentes. En el primero faltan respuestas al azar. En el segundo faltan más respuestas en ciertas familias de asuntos. Con los mismos aciertos latentes, la composición de lo que queda puede cambiar la decisión estadística.

## Criterio y datos

El parámetro p es la probabilidad marginal de identificar correctamente el origen de una respuesta **antes de las pérdidas**. El ensayo explora un margen de diez puntos a cada lado de 0,50. El intervalo completo debe quedar estrictamente dentro del margen. Se mantiene el valor crítico de la [calibración](calibracion.md). Cambian el número de familias y lectores y la posibilidad de que la omisión dependa de la familia.

Se programan 80 familias, dos cuestiones y 64 lectores simulados, con 160 lecturas por persona hipotética. Son 10.240 lecturas potenciales por experimento. Cada una de las tres probabilidades da lugar a 20.000 experimentos. Cada experimento genera tres análisis relacionados. Las 180.000 evaluaciones proceden de 60.000 experimentos, con cero inconclusos.

Se exigieron simultáneamente las seis cotas superiores en frontera de hasta 5 % y las tres inferiores de potencia de al menos 90 %. Se aplicaron límites binomiales unilaterales a razón de 0,05 dividido entre nueve. El diseño se acepta únicamente si cumple las nueve condiciones.

| p | Escenario | Equivalencias | Cota | Evaluación |
|---:|---|---:|---:|---|
| 0,40 | Base | 498 | Superior 2,784 % | Cumple |
| 0,40 | Mayor heterogeneidad | 481 | Superior 2,694 % | Cumple |
| 0,40 | Pérdida selectiva | 1.047 | Superior 5,648 % | **Falla** |
| 0,60 | Base | 491 | Superior 2,747 % | Cumple |
| 0,60 | Mayor heterogeneidad | 475 | Superior 2,662 % | Cumple |
| 0,60 | Pérdida selectiva | 206 | Superior 1,226 % | Cumple |
| 0,50 | Base | 19.847 | Inferior 99,064 % | Cumple |
| 0,50 | Mayor heterogeneidad | 18.538 | Inferior 92,210 % | Cumple |
| 0,50 | Pérdida selectiva | 18.260 | Inferior 90,782 % | Cumple |

## Qué cambia cuando se pierden otras lecturas

La comparación emparejada comparte sorteos familiares, efectos del lector, residuos y números uniformes. Los dos escenarios comparados fijan la misma varianza latente de lector, 0,20. En uno se omite al azar con probabilidad 0,10. En el otro la probabilidad de omisión es 0,02 para efectos familiares negativos y 0,18 para los demás. En el modelo probit usado, un efecto negativo eleva la probabilidad de acierto. Así se retiene una proporción mayor de lecturas con más aciertos esperados.

| p | Solo selectiva | Solo aleatoria | Diferencia en puntos porcentuales | Error de Monte Carlo en puntos |
|---:|---:|---:|---:|---:|
| 0,40 | 566 | 0 | +2,830 | 0,117 |
| 0,60 | 0 | 269 | −1,345 | 0,081 |
| 0,50 | 409 | 687 | −1,390 | 0,165 |

Si a y b son las dos columnas de discordancia y n el número de pares, la diferencia es (a − b)/n. Su error estándar emparejado es la raíz de (a + b − (a − b)²/n) / (n(n − 1)). El límite superior de 5,648 % incumple la condición. Este resultado no basta para afirmar que la tasa poblacional supera el 5 %.

## Controles

La [comprobación de agregados](../papers/serie/potencia/contraste_candidato.py) usa la biblioteca estándar. El [cotejo analítico](../papers/serie/potencia/cotejo_analitico.py) emplea SciPy para calcular los límites por cuantiles beta y hacer un diagnóstico de sesgo posterior. Las cotas se separan del valor original en menos de 1,87 × 10⁻¹⁴.

```sh
python -B -m unittest test_serie_candidato_resultado
python -B -m papers.serie.potencia.contraste_candidato
python -B -m unittest test_serie_candidato test_serie_cotejo_analitico
python -B -m papers.serie.potencia.cotejo_analitico papers/serie/potencia/resultado_candidato.json
```

Para repetir los sorteos con Python 3.13.11 y NumPy 2.2.6, utilice una ubicación de salida nueva. El módulo de presupuesto se incluye porque el candidato verifica su código y utiliza su función de huella. El cálculo de presupuesto anterior es otro experimento.

```sh
python -B -m papers.serie.potencia.candidato --out candidato_reproduccion.json
```

La repetición interna con el plan y código originales produjo los mismos 11.714 bytes de agregados con SHA-256 `27c02a3236a7edf8e6b01b9ec9446d3a6a22c58507713b77f6868d522de51e98`. Esta coincidencia permite auditar el cálculo. El análisis usó solo simulaciones, sin personas ni textos judiciales. Los efectos de la fatiga o un abandono completo de lectores siguen abiertos. Antes de elegir otro tamaño de muestra se necesita un piloto independiente que permita describir el mecanismo de pérdida.
