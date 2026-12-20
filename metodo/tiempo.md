# Identidad y ámbito temporal · B3

`tiempo.mjs` exporta dos funciones puras ES, disponibles sin red ni dependencias. Las entradas son objetos de datos JSON. Toda referencia, intervalo y fuente procede de una declaración explícita. El módulo comprueba su estructura, identidad y relación temporal, sin consultar documentos ni verificar su contenido o vigencia jurídica.

## Contrato

```js
import { evaluarTiempo, resolverExpresion } from './docs/tiempo.mjs';
const ambito = {
  jurisdiccion: 'Jurisdicción ficticia',
  sujeto: 'Sujeto hipotético',
  acto: 'Acto X',
  proposicion: 'Cuestión 1'
};
const referencia = {
  tipo: 'Norma ficticia', documento: 'Obra A', version: 'v1',
  sha256: '1'.repeat(64), localizador: 'Pasaje A', ...ambito
};
const evidencia = {
  id: 'EV1', fuente: 'Fuente sintética declarada',
  sha256: '2'.repeat(64), fecha: '2025-01-01'
};
const intervalo = { desde: '2025-01-01', hasta: '2025-01-05' };
const comun = { fecha: '2025-01-04', corte: '2025-01-20', ambito };
const r = evaluarTiempo({
  ...comun,
  pasajes: [{ id: 'E1', referencia, evidencia, intervalo, sentido: 'favorable' }]
});
const a = resolverExpresion({
  ...comun, alias: 'pasaje-a',
  registros: [{ id: 'R1', alias: 'pasaje-a', referencia, evidencia, intervalo }]
});
```

El ejemplo contiene exclusivamente rótulos, fechas y huellas sintéticos. Una identidad fija contiene el tipo y documento de la obra, la expresión por versión y SHA-256, localizador, jurisdicción, sujeto, acto y proposición. Las claves devueltas son arrays de esos componentes, sin concatenaciones ambiguas. `claveObra=[tipo,documento,jurisdiccion]`, `claveExpresion=[...claveObra,version,sha256]` y `clavePasaje=[...claveExpresion,localizador,sujeto,acto,proposicion]`. Identidades incompletas producen claves nulas en el nivel correspondiente. Las comparaciones son exactas; los dígitos hexadecimales de SHA-256 se comparan en minúscula. La huella se valida por formato, sin comprobación de bytes.

Fechas de calendario Gregorianas `YYYY-MM-DD`. `fecha` es el día de aplicación interrogado y `corte`, el último día de disponibilidad de evidencia permitida en el análisis. Son independientes; una reconstrucción retrospectiva puede utilizar una fuente conocida después de la fecha interrogada, siempre que sea anterior o igual al corte indicado. `evidencia.fecha` significa día de disponibilidad declarado, sin inferirlo de la fecha de la expresión. El intervalo se declara como `{desde,hasta}` y es semiabierto `[desde,hasta)`. Un `hasta:null` expreso indica final abierto respaldado por la fuente indicada. Un intervalo ausente, invertido, vacío, incompleto o con fecha inválida deja la aplicabilidad desconocida.

## Evaluación por proposición

`evaluarTiempo({fecha,corte,ambito,pasajes})` devuelve `{estado,fecha,corte,ambito,pasajes,tensiones,diagnosticos,vinculante,ejecutable}`. La UI dispone de una traza ordenada por ID para cada pasaje: `id,referencia,intervalo,evidencia,claveObra,claveExpresion,clavePasaje,sentido,estado,explicacion`.

| Estado de cada pasaje | Significado |
|---|---|
| aplicable_declarado | Identidad completa, fuente disponible al corte, intervalo declarado comprende fecha, ámbito y sentido explícitos |
| fuera_intervalo | La fecha está fuera del intervalo declarado |
| fuera_ambito | Algún componente del ámbito difiere explícitamente |
| evidencia_futura | Disponibilidad declarada posterior al corte |
| applicability_unknown | Falta acreditar identidad, intervalo, fuente, fecha de evidencia o sentido |

El estado global será `tension_review` cuando haya uno o más pares de sentidos opuestos entre los aplicables. Cada par aparece en `tensiones:[{pasajes:[idFavorable,idRestrictiva],explicacion}]`. Una coincidencia temporal requiere revisión de contenido y contexto antes de atribuir incompatibilidad normativa. Cuando hay aplicables de un solo sentido, `aplicabilidad_declarada`. Si no hay aplicables pero sí datos desconocidos, `applicability_unknown`. Si todas las entradas están excluidas o no hay entradas, `sin_pasajes`. Una consulta malformada o identificadores repetidos produce `invalido`. Una entrada desconocida conserva su estado y posible proposición sin alterar las aplicables respaldadas. `vinculante` y `ejecutable` siempre son falsos.

## Resolución por alias

`resolverExpresion({alias,fecha,corte,ambito,registros})` devuelve `{estado,fecha,corte,ambito,alias,referencia,candidatos,diagnosticos,vinculante,ejecutable}`. Cada candidato tiene la misma traza que un pasaje, con `alias` en lugar de `sentido`. `fuera_alias` registra una referencia de otro alias.

`expresion_fijada` exige una única identidad completa acreditada al corte y comprendida por la fecha. Varios respaldos de la idéntica referencia son compatibles. Si otra entrada incompleta ya identifica inequívocamente esa misma referencia, queda registrada como desconocida sin alterar la fijación. Una entrada incompleta de otra referencia o sin identidad íntegra puede introducir ambigüedad, por lo que la respuesta será `expresion_historica_no_verificada` con `referencia:null`. También se usa ese estado si hay varias referencias acreditadas distintas o ninguna elegible. La evidencia posterior al corte se excluye incluso si declara el mismo alias. Una consulta malformada devuelve `invalido`. Una referencia fijada permite señalar un pasaje documental; la vigencia y la aplicación normativa requieren verificación jurídica separada.

## Pruebas reproducibles

```powershell
node.exe --test pruebas/tiempo.test.mjs
# Si se bloquea la creación de procesos hijos de Node:
node.exe --test --test-isolation=none pruebas/tiempo.test.mjs
```

Los ocho controles utilizan datos estrictamente sintéticos y verifican sucesión sin tensión, superposición con revisión, reversión del orden de registros, intervalos abiertos explícitos, fechas e inversiones inválidas, exclusión por el corte de evidencia, proposición y ámbito, claves, sentido, huellas, duplicados, alias temporal y ambigüedad.
