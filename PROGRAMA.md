# Programa de verificación · versión 1

**¿Qué cambia si un hecho es falso en vez de desconocido?** Una norma de ejemplo permite un acto en ausencia de una excepción. Si el hecho constitutivo está acreditado y la excepción está refutada, podemos contrastar esa consecuencia. Si nadie ha valorado la excepción, queda abierta. La diferencia es una premisa y se debe ver en el resultado.

## 1. Punto de partida

Para la misma jurisdicción, versión, acto, sujeto, momento y proposición, el núcleo impide certificar a la vez una afirmación y su negación. Esta es una decisión de diseño sobre las conclusiones admisibles. La realidad puede contener testimonios enfrentados y disposiciones en conflicto.

| Soporte admitido a favor | Soporte admitido en contra | Estado | Puede certificar |
|---|---|---|---|
| 0 | 0 | Sin dato | Se abstiene |
| 1 | 0 | Afirmada | V |
| 0 | 1 | Negada | F |
| 1 | 1 | Conflicto | Se abstiene y devuelve las referencias de ambas posiciones |

Cada bit indica existencia de soporte. Contar dos veces el mismo documento no le da más peso. Un dato de otra versión no altera esta conclusión. La función `rastrear` devuelve las piezas de cada signo. Lean comprueba que cada una pertenece a la entrada, corresponde a la misma clave y lleva el signo solicitado. Solo se devuelve un conflicto cuando existen rastros de ambas posiciones, y a la inversa. Esta propiedad preserva las procedencias recibidas. No examina su autenticidad.

La [demostración en Lean](formal/Nucleo.lean) presupone que alguien ha establecido la identidad y la admisibilidad. La coherencia de una deducción deja abierta la validez de sus premisas.

## 2. De la lógica al ordenamiento

Una comunidad organiza sus instituciones mediante decisiones constituyentes. El sistema registra como premisas revisables el ordenamiento elegido, las fuentes que reconoce, sus fechas y las atribuciones de autoridad. De una tautología lógica por sí sola no se deducen las instituciones de un país.

1. Identificar la fuente constitutiva, su versión, ámbito y vigencia en el momento del hecho. Explicitar los supuestos de reconocimiento y la evidencia documental.
2. Localizar la norma que habilita al órgano para emitir otra regla y sus límites. Conservar el bloque normativo, los incisos y las remisiones.
3. Expresar destinatario, acto, modalidad, condiciones, excepciones y consecuencia. Anotar las lecturas alternativas y la razón por la cual un revisor eligió una.
4. Identificar los documentos de cada parte y las reglas que gobiernan su admisión. La aportación de una pieza, su autenticidad y el reconocimiento de un hecho son pasos diferentes.
5. Evaluar las condiciones en el momento pertinente. Una norma superior sobre otra materia no desplaza una regla aplicable. Una prioridad necesita fundamento, relación explícita, alcance compartido y activación comprobada.
6. Si dos efectos incompatibles siguen en pie, exponer sus rutas. Para investigar cómo cambiaría la respuesta se fijan las reglas y se varían únicamente las hipótesis autorizadas. Enumerar todas las alternativas del mismo tamaño antes de atribuir unicidad.

Especialidad, sucesión temporal, competencia y precedencia necesitan justificación para el caso. Este esquema no fija una preferencia universal entre ellas. Una decisión de interpretación que siga en disputa exige revisión. Los ejemplos de asamblea son modelos didácticos.

## 3. Orden de aceptación

```mermaid
flowchart LR
  B0["B0 Control"] --> B1["B1 Coherencia"]
  B1 --> B2["B2 Activación"]
  B1 --> B3["B3 Documento"]
  B2 --> B4["B4 Expedientes"]
  B3 --> B4
  B4 --> B5["B5 Mapa y cambios"]
  B2 --> B6["B6 Conjeturas"]
  B3 --> B7["B7 Lector"]
  B5 --> B8["B8 Recorrido"]
  B6 --> B8
  B7 --> B8
```

El [plan](plan/etapas.json) fija las condiciones antes de ejecutar. Cada etapa depende de sus predecesoras. Un fallo produce rojo. Las descendientes no se ejecutan y muestran cuál es el bloqueo. Una rama independiente puede continuar. Las pruebas del propio verificador incluyen contratos alterados, ciclos, órdenes inválidos, omisiones y cambios en las entradas.

## 4. Reproducción

Use Python 3.11 o posterior y Lean 4.24.0 para repetir el recibo de referencia. Los controles admiten también Lean 4.37.1 como ensayo de compatibilidad. El recibo registra la versión usada y el cotejo exige la misma versión. Para los módulos de navegador se requieren Node.js 24 y Chrome con Playwright para Python. El primer recorrido necesita solo Python y Lean.

```sh
python -B verificar.py --hasta B1
python -B pruebas/nucleo.py
```

El argumento opcional `--lean` del verificador selecciona un ejecutable local. Para la comprobación íntegra ejecute `python -B verificar.py --comprobar` desde la raíz después de instalar las dependencias. Solo `--emitir` reemplaza el recibo local. Los conteos de controles se refieren a pruebas individuales de los corredores de pruebas o a una ejecución de un comprobador que agrupa varios teoremas. Se mantienen separados de los recuentos de artículos, casos y teoremas.

Cada ejecución recalcula las pruebas sin reutilizar el color de las anteriores. Se vinculan mediante SHA-256 los insumos de cada etapa y las huellas de sus antecesoras. El recibo sirve para repetir el ensayo en el mismo código. Un cambio de objetivo o criterio exige documentar la diferencia, versionar el plan con revisión y ejecutar de nuevo. El control de versiones permite comparar ambos resultados. La huella detecta cambios respecto al código publicado. Una persona con capacidad para cambiar el verificador también podría cambiar su criterio, de ahí la necesidad de revisión independiente.

### 4.1. Comprobación por expediente

El [protocolo de derivación](plan/derivacion-v1.json) conserva las nueve etapas. B8 comprueba también la [prueba por expediente](metodo/derivacion.md) con sus entradas, la exportación y la ejecución de Lean. Cualquier modificación de estos materiales invalida la huella afectada y exige una ejecución nueva. Una cita al final de una oración se reconoce sin confundir el identificador con sus extensiones. El control de regresión de este caso pertenece a B4.

### 4.2. Contrastes incorporados a la edición 2

Se mantiene la misma secuencia de nueve etapas y la misma separación entre la verificación técnica y el juicio jurídico.

- **B6** repite los ejemplos de [activación administrativa y fecha](metodo/administracion.md) y el [desempate](metodo/desempate.md). El estudio de pérdida contrasta tres predicados y dos niveles de información. Se examinan los pesos de cada clase en Lean, se demuestra la frontera completa sobre perfiles individuales y se rechazan catorce enunciados falsos. El navegador verifica que las acciones de cada punto generan los errores y abstenciones anunciados.
- **B8** incorpora la [identificación de fundamentos](metodo/identificacion.md), el índice de 31 secciones, las huellas de los cinco PDF, la comprobación de agregados y el recálculo de la tabla estadística. La repetición completa del piloto, de las 240.000 simulaciones de seguimiento y del [diseño de 10.240 lecturas](metodo/seleccion.md) exige las versiones fijadas en el [protocolo de reproducción](metodo/calibracion.md) y se ejecuta por separado.

La condición de aceptación de cada cálculo es pública. Un control verde permite seguir el recorrido técnico. Para usar el resultado fuera del modelo harían falta las comprobaciones que siguen.

## 5. Qué se necesita para avanzar en la investigación

El resultado técnico y la aceptación jurídica se registran por separado. La segunda requiere verificar el corpus y la edición, validar la interpretación con juristas independientes, someter el protocolo a revisión ética cuando corresponda, registrar hipótesis y evaluar en una muestra reservada. El verificador carece de una opción para autorizar la práctica judicial. Los ejemplos públicos no contienen expedientes de personas reales.
