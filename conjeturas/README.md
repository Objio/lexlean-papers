# LEXLEAN RD · Exploración aritmética de quórum y mayorías

El programa permite comprobar de forma independiente los recuentos de [P4](../papers/P4.md) y explorar regularidades de crecimiento en el mismo modelo. La entrada describe todos los perfiles enteros con `m ≥ 1`, `0 ≤ p ≤ m` y `0 ≤ v ≤ p`, donde `m` es la base de miembros, `p`–los presentes y `v`–los votos afirmativos.

## Modelo y resultados de búsqueda

El quórum exige `2p > m`. El umbral estricto exige `3v > 2p` y el inclusivo `3v ≥ 2p`. La decisión completa de cada fase exige quórum y su umbral.

| Medida en matrículas de 1 a 32 | Ternas |
|---|---:|
| Universo | 6.544 |
| Con quórum | 4.760 |
| Admitidas por el umbral estricto si se omite quórum | 591 |
| Admitidas por el inclusivo si se omite quórum | 698 |
| Anteriores inclusivas, con presentes positivos | 666 |
| Diferencia entre fases con quórum | 90 |

El testigo `m=32, p=16, v=16` expresa unanimidad de los presentes y falta de quórum. Permite detectar un falso positivo causado por suprimir el requisito de presencia. La frontera `m=32, p=18, v=12` satisface el quórum y el umbral inclusivo. El operador estricto exige un voto afirmativo adicional. Cuando `p=0`, la fracción de votos favorables entre presentes carece de denominador válido. La desigualdad algebraica inclusiva admite ese punto, de modo que se conserva y se identifica por separado en el recuento.

## Agregación para dominios grandes

Para un límite `M` hay `comb(M+3,3)-1` ternas. Para cada `p>0` con ausencia de quórum, las matrículas que lo permiten son `m=2p,…,M`, con multiplicidad `M+1-2p`. El número de votos favorables admitidos por umbral estricto es `ceil(p/3)`, y por el inclusivo es `floor(p/3)+1`. Con `p=0` hay una terna adicional por matrícula en el modelo inclusivo.

La agregación rápida separa `p=3k+r` por sus tres residuos. En cada clase las pérdidas se suman mediante las fórmulas de las series de enteros y cuadrados, porque el peso de la matrícula y el número de votos admisibles son lineales en `k`. El recuento requiere un número fijo de operaciones aritméticas, con enteros de precisión arbitraria. La duración concreta depende de la longitud de esos enteros.

La diferencia de fases con quórum aparece precisamente cuando `p` es múltiplo de tres. Para cada `m` su multiplicidad es `floor(m/3)-floor(m/6)`. El oráculo lineal calcula esas mismas métricas con otro orden de sumación y se contrasta en una matrícula límite de 100.003.

## Descubrir regularidades y someterlas a contraste

La búsqueda enumera las ternas de las matrículas 1–32 y extrae los mínimos de presencia y voto. Busca el menor periodo observado cuyo desplazamiento produzca un incremento constante, con repetición suficiente dentro del intervalo. Para los conteos acumulados estudia diferencias finitas por clase residual y elige el menor grado y periodo que satisface el criterio en la búsqueda. Los coeficientes de Newton se fijan con esas observaciones.

La reserva usa matrículas 33–128 para contrastar las predicciones de la búsqueda. Las matrículas 33–64 se enumeran completas, de modo que tanto sus conteos incrementales como sus mínimos tienen un control independiente. También se contrastan la agregación lineal y la rápida, y las extrapolaciones en seis tamaños hasta un billón en escala larga (`10^12`). El archivo JSON representa los grandes conteos como cadenas decimales para preservar la precisión al consumirlos desde JavaScript.

El periodo observado de los mínimos de voto inclusivo y estricto es seis miembros con incremento de dos votos. La regularidad coincide con los teoremas [periodoInclusivo y periodoEstricto](../formal/Quorum.lean) de la fuente Lean existente, que también contiene las cotas y los testigos de alcanzabilidad. Esta ejecución Python no compila Lean.

El programa intenta además refutar deliberadamente la omisión del quórum, la identificación de ambas fases, la versión inclusiva del quórum, la interpretación de la votación sin presentes, un supuesto periodo de cinco con incremento dos y un crecimiento cuadrático ajustado únicamente a tres totales iniciales. Los contraejemplos explican qué condición puede perderse. Los recuentos por sí mismos no adjudican un procedimiento y la evidencia finita de crecimiento no constituye una prueba universal.

La exploración se realiza después de conocer P4. La reserva es una separación computacional reproducible dentro del modelo, sin afirmación de preregistro o contraste ciego independiente. Los resultados se restringen a las definiciones aritméticas y a sus dominios de prueba.

## Reproducción

Desde la carpeta `conjeturas` de la distribución:

```powershell
python.exe -B -m unittest -v test_conjeturas
python.exe -B conjeturas.py --out resultado_nuevo.json
```

El JSON es determinista, no contiene duraciones, fechas de ejecución ni datos reales. Sin `--out` se escribe en salida estándar. Si alguna verificación falla, el programa conserva los testigos en el informe y termina con código de salida 1. El contraste completo usa la biblioteca estándar de Python.
