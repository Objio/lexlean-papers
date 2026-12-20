# Caso sintético · inferencia de hechos y consecuencias

`casos.mjs` es un módulo ES autónomo para la demostración pública. No contiene dependencias, llamadas externas ni ejecución de texto. Exporta `evaluarCaso(caso)` y `casoEjemplo()`. Todas las personas, fuentes, textos y actuaciones del ejemplo son construcciones didácticas.

## Dos cambios mínimos, dos respuestas

El caso de ejemplo tiene tres partes. Su mapa inicial contiene 19 nodos y 22 relaciones. La salida condicional del acto de envío es una prohibición. Se permiten dos ensayos, manteniendo fijas las reglas.

| Modificación hipotética | Resultado del modelo |
|---|---|
| Refutar el aviso antes dado por probado | El motor se abstiene sobre el acto. Deja de haber una consecuencia afirmada. |
| Probar la excepción antes refutada | El motor devuelve el permiso condicional del acto. |

Cada alternativa modifica un solo hecho. Un cambio de tamaño cero conserva la salida. Los dos ensayos agotan la lista de cambios permitidos de tamaño uno, por eso el resultado mínimo tiene dos soluciones. Esto se refiere a un modelo sintético. El programa no sugiere alterar una prueba y preserva por separado los hechos de partida.

### Cómo examinar el caso en Lean

El [método de derivación](derivacion.md) comprueba el par de permiso y prohibición. Distingue el menor cambio de efecto del menor cambio que lleva a un diagnóstico concreto. El aviso, aunque se utilice en ambas reglas, solo cuesta una unidad. La [solicitud](../ejemplos/derivacion/solicitud.json) conserva la tercera regla, que queda fuera de la conclusión sobre el envío.

## Integración desde la raíz del proyecto

```js
import { evaluarCaso, casoEjemplo } from './docs/casos.mjs';
const caso = casoEjemplo();
const primera = evaluarCaso(caso);
const prueba = caso.pruebas.find(p => p.id === 'E5');
Object.assign(prueba, { admision: 'admitida', autentica: true, contradiccion: true });
const hecho = caso.hechos.find(h => h.id === 'H_ENTREGA');
Object.assign(hecho, {
  valoracion: 'probado',
  estandar: 'Estándar sintético revisado',
  motivo: 'El juzgador sintético adopta E5 tras examinar su contenido y contradicción.'
});
const segundo = evaluarCaso(caso);
```

El primer resultado presenta oposición entre N_SUP y N_INF. La regla superior N_SUP prevalece bajo los supuestos declarados y el hecho H_ENTREGA queda pendiente. El segundo agrega la consecuencia hipotética N_ENTREGA.

La salida incluye:

- `estado` general: **invalido** (contrato o referencias inconsistentes), **abstencion** (indeterminación sin consecuencia), **parcial** (consecuencias condicionales independientes de cuestiones pendientes) o **condicional** (supuestos revisados, incluso cuando ninguna regla resulta aplicable).
- `hechos`: estado, IDs de pruebas, desglose de apoyos/refutaciones y cada prueba con su estado y requisitos pendientes.
- `reglas`: estado **aplicable_condicional**, **no_aplica**, **exceptuada**, **pendiente**, **no_revisada**, **desplazada** o **conflicto**, con explicación.
- `conflictos`: reglas y acto, estado **resuelto_jerarquia**, **sin_resolver**, **potencial** y explicación. La oposición se detecta entre prohibición y permiso u obligación sobre el mismo acto.
- `consecuencias`: identificador de regla, efecto y acto, exclusivamente de las reglas condicionalmente aplicables. La salida contiene siempre `vinculante:false` y `ejecutable:false`.

Una prueba se utiliza con identificación de documento, SHA-256 de formato válido, página positiva, medio y fundamento probatorio, signo explícito, admisión revisada, autenticidad y contradicción afirmativas. El fundamento probatorio es un rótulo declarado, distinto de las reglas sustantivas. Una prueba excluida expresamente queda registrada. La admisión pendiente o cualquier requisito probatorio incompleto impide cerrar el hecho. La valoración probada exige apoyo admisible. La refutada exige refutación admisible. También se exige estándar y razón expresa del juzgador. Los apoyos opuestos se conservan con sus IDs. La máquina constata la valoración declarada y la razón registrada, sin ponderar suficiencia ni inferir por cantidad de documentos. Los ejemplos de SHA-256 corresponden al contenido exacto del rótulo sintético en `documento`, no a un archivo material.

Cada regla requiere fuente, acto y revisión. Su rango y relaciones de superioridad declaradas se validan, al igual que todos los IDs. Las excepciones deben resolverse expresamente. La prioridad exige una relación declarada y revisada, con rango menor en la regla superior. Un superior desplazado deja de competir. Si el superior que desplazó una regla queda en conflicto, se conserva la abstención para la inferior. La oposición potencial con una regla pendiente impide afirmar una consecuencia cuando la relación de prioridad no basta para resolverla. El acto se compara por nombre normalizado en caja, espacios y Unicode. Identificar dos formulaciones distintas como el mismo acto requiere el supuesto explícito del diseñador.

Cuando hay elementos admisibles de signo opuesto, el motivo debe identificar al menos un elemento favorable a la valoración y cada elemento contrario. Se recomienda delimitar los identificadores mediante corchetes (por ejemplo, `[E1]` y `[E2]`). Esta comprobación permite rastrear la razón declarada. La adecuación jurídica de su contenido requiere revisión humana.

Una valoración vacía queda pendiente. El acto ausente o una lista ausente de requisitos o excepciones invalida el contrato. Una lista explícitamente vacía está permitida. Los estados de prueba y revisión son declaraciones del usuario, no verificaciones documentales independientes. Confirmar autenticidad, admisibilidad, vigencia, aplicabilidad, estándar y suficiencia pertenece a una actividad jurisdiccional o de investigación externa a este módulo.

## Mapa de activación y contrafactuales

`mapa.mjs` reutiliza las reglas de evaluación de `casos.mjs`. Ambos módulos ES son portables al navegador moderno y a Node.

```js
import { casoEjemplo } from './docs/casos.mjs';
import { mapaActivacion, contrafactualesMinimos } from './docs/mapa.mjs';
const caso = casoEjemplo();
const mapa = mapaActivacion(caso);
const alternativas = contrafactualesMinimos(caso, {
  acto: 'activar envío hipotético',
  hipotesis: [
    { hecho: 'H_AVISO', valor: 'refutado', motivo: 'Supuesto alternativo: el aviso no ocurrió.' },
    { hecho: 'H_EXCEPCION', valor: 'probado', motivo: 'Supuesto alternativo: hubo excepción.' }
  ],
  limiteEvaluaciones: 4096
});
```

`mapaActivacion(caso)` devuelve `{estado,nodos,aristas,diagnosticos,evaluacion,vinculante,ejecutable}`. Cada nodo contiene `id,tipo,estado,activo,explicacion,referencia` y su metadato específico. Cada arista contiene `desde,hasta,tipo,activo,explicacion`. Los IDs tienen prefijo para evitar colisiones entre clases distintas. La evaluación inválida devuelve listas vacías y sus diagnósticos.

| Tipo de nodo | Condición de activación |
|---|---|
| parte | Parte declarada |
| prueba | Prueba utilizable, incluso de signo contrario |
| hecho | Valoración determinada, probada o refutada |
| fuente | Revisión de fuente declarada |
| regla | Aplicable condicionalmente |
| acto | Tiene al menos un efecto condicional |

Las aristas `presenta`, `apoya`, `refuta`, `fundamenta`, `requiere`, `excepcion`, `superior`, `superior_transitivo`, `consecuencia` y `oposicion` distinguen relaciones locales. Una arista de requisito activa significa que el hecho está probado. Una de excepción activa significa que la excepción probada bloquea la regla. Una de prioridad activa indica desplazamiento por la superior aplicable (directo o transitivo). Una de oposición activa indica conflicto actual o potencial. La presentación de una prueba queda registrada incluso si está excluida. Un nodo de hecho refutado activo señala determinación, no verdad positiva. Estas relaciones son trazables por sus motivos y estados. Una arista activa por sí sola no certifica validez jurídica.

`contrafactualesMinimos(caso,{acto,hipotesis,limiteEvaluaciones})` mantiene una copia de las reglas evaluadas y de las acreditaciones iniciales. Cada hipótesis exige exactamente `hecho,valor,motivo`, un ID distinto de hecho acreditado y el valor opuesto al inicial (`probado` ↔ `refutado`). Se acepta una hipótesis por hecho. Un hecho pendiente o controvertido exige acreditación previa. La evaluación hipotética sustituye únicamente el valor lógico bajo el supuesto explícito, conserva las pruebas originales y no modifica la entrada. Se comparan los conjuntos ordenados de efectos condicionales de un acto normalizado, por ejemplo `['prohibe']` y `['permite']`. Cambiar las reglas que sustentan el mismo efecto no cuenta como cambio de salida.

La respuesta contiene `estado,acto,salidaOriginal,minCambios,alternativas,evaluaciones,exhaustivo,diagnosticos,vinculante,ejecutable`. Cada alternativa contiene `cambios` (con `hecho,desde,valor,motivo,hipotetico:true`), `salida` y `estadoEvaluacion`. Siempre se marcan `vinculante:false` y `ejecutable:false`.

| Estado | Alcance |
|---|---|
| unico | Exactamente una alternativa de cardinalidad mínima |
| multiples | Todas las alternativas de cardinalidad mínima |
| no_posible | Ningún subconjunto de las hipótesis declaradas cambia los efectos |
| agotado | Se alcanzó el límite antes de terminar una cardinalidad. Las alternativas observadas y la cardinalidad quedan provisionales |
| invalido | Caso, acto, lista de hipótesis o límite incorrectos |

Se exploran subconjuntos por cardinalidad creciente y se completa el primer nivel con solución. `exhaustivo:true` certifica la enumeración de todos los niveles hasta el mínimo o de todos los subconjuntos si el resultado es `no_posible`. El límite predeterminado es 4096 evaluaciones alternativas (la evaluación inicial no cuenta), con crecimiento potencial de 2ⁿ−1. Una lista vacía produce `no_posible` con cero evaluaciones. El ejemplo devuelve `multiples`, `minCambios:1`, `salidaOriginal:['prohibe']`, y dos alternativas cuyos efectos respectivos son [] y ['permite']. El conjunto vacío de efectos expresa ausencia de consecuencia condicional afirmada. No significa permiso, prohibición, rechazo o conclusión jurisdiccional. Su causa se estudia en los estados y motivos de evaluación.

## Pruebas

```powershell
node.exe --test pruebas/casos.test.mjs pruebas/mapa.test.mjs
# En estaciones con procesos hijos bloqueados:
node.exe --test --test-isolation=none pruebas/casos.test.mjs pruebas/mapa.test.mjs
```

Las pruebas verifican el contrato, invariantes de oposición, jerarquía, excepciones y abstención (2187 configuraciones de tres hechos y tres reglas), todas las máscaras no vacías de tres requisitos para el mínimo, alternativas múltiples, límites, trazabilidad directa y transitiva, y aislamiento de la entrada. Son pruebas finitas de la implementación y no demostraciones generales ni contrastes con decisiones judiciales.
