import test from 'node:test';
import assert from 'node:assert/strict';
import { evaluarCaso, casoEjemplo, prepararHipotesis } from '../docs/casos.mjs';
import { mapaActivacion, contrafactualesMinimos } from '../docs/mapa.mjs';

const acto='activar envío hipotético';
const cambios=[
  {hecho:'H_AVISO',valor:'refutado',motivo:'Supuesto alternativo: el aviso no ocurrió.'},
  {hecho:'H_EXCEPCION',valor:'probado',motivo:'Supuesto alternativo: hubo excepción.'},
];
const porId=(xs,id)=>xs.find(x=>x.id===id);
const arista=(mapa,desde,hasta,tipo)=>mapa.aristas.find(a=>a.desde===desde&&a.hasta===hasta&&a.tipo===tipo);

test('mapa conserva prueba contraria, excepción refutada, regla desplazada y acto pendiente',()=>{
  const c=casoEjemplo(), before=structuredClone(c);
  const m=mapaActivacion(c);
  assert.deepEqual(m.evaluacion,evaluarCaso(c));
  assert.equal(porId(m.nodos,'prueba:E2').activo,true);
  assert.equal(porId(m.nodos,'prueba:E5').activo,false);
  assert.equal(porId(m.nodos,'hecho:H_EXCEPCION').estado,'refutado');
  assert.equal(porId(m.nodos,'regla:N_INF').activo,false);
  assert.equal(porId(m.nodos,'regla:N_SUP').activo,true);
  assert.equal(arista(m,'prueba:E2','hecho:H_AVISO','refuta').activo,true);
  assert.equal(arista(m,'hecho:H_EXCEPCION','regla:N_SUP','excepcion').activo,false);
  assert.match(arista(m,'hecho:H_EXCEPCION','regla:N_SUP','excepcion').explicacion,/no bloquea/);
  assert.equal(arista(m,'hecho:H_AVISO','regla:N_SUP','requiere').activo,true);
  assert.equal(arista(m,'regla:N_SUP','regla:N_INF','superior').activo,true);
  assert.ok(m.nodos.some(n=>n.tipo==='acto'&&n.estado==='sin_consecuencia'));
  assert.ok(m.nodos.every(n=>typeof n.activo==='boolean'&&n.explicacion));
  assert.ok(m.aristas.every(a=>typeof a.activo==='boolean'&&a.explicacion));
  const ids=new Set(m.nodos.map(n=>n.id));
  assert.equal(ids.size,m.nodos.length);
  assert.ok(m.aristas.every(a=>ids.has(a.desde)&&ids.has(a.hasta)));
  assert.deepEqual(c,before);
  assert.deepEqual(m,mapaActivacion(c));
});

test('el mapa presenta una prioridad transitiva cuando la regla intermedia está inactiva',()=>{
  const c=casoEjemplo();
  const inferior=porId(c.reglas,'N_INF');
  const intermedia={...inferior,id:'N_MED',rango:2,requiere:['H_EXCEPCION'],superiores:['N_SUP']};
  Object.assign(inferior,{rango:3,superiores:['N_MED']});
  c.reglas.push(intermedia);
  const m=mapaActivacion(c);
  assert.equal(porId(m.nodos,'regla:N_MED').estado,'no_aplica');
  assert.equal(porId(m.nodos,'regla:N_INF').desplazadaPor,'N_SUP');
  assert.equal(arista(m,'regla:N_SUP','regla:N_INF','superior_transitivo').activo,true);
  assert.equal(arista(m,'regla:N_MED','regla:N_INF','superior').activo,false);
});

test('una valoración hipotética conserva evidencia y reglas congeladas incluso ante mutaciones de resultados previos',()=>{
  const c=casoEjemplo(), antes=evaluarCaso(c);
  const preparado=prepararHipotesis(c,cambios);
  assert.deepEqual(preparado.original,antes);
  const h=porId(preparado.evaluar([0]).hechos,'H_AVISO');
  const original=porId(antes.hechos,'H_AVISO');
  assert.equal(h.estado,'refutado');
  assert.equal(h.estadoOriginal,'probado');
  assert.equal(h.hipotetico,true);
  assert.deepEqual(h.detallePruebas,original.detallePruebas);
  h.detallePruebas.length=0;
  const previo=porId(preparado.evaluar([]).hechos,'H_AVISO');
  assert.deepEqual(previo.detallePruebas,original.detallePruebas);
  c.reglas.length=0;
  assert.deepEqual(preparado.evaluar([]).consecuencias,antes.consecuencias);
});

test('contrafactuales de cardinalidad mínima múltiples, sin introducir evidencia ni cambiar reglas',()=>{
  const caso=casoEjemplo(), antes=structuredClone(caso);
  const r=contrafactualesMinimos(caso,{acto,hipotesis:cambios});
  assert.equal(r.estado,'multiples');
  assert.equal(r.exhaustivo,true);
  assert.deepEqual(r.salidaOriginal,['prohibe']);
  assert.equal(r.minCambios,1);
  assert.equal(r.evaluaciones,2);
  assert.deepEqual(r.alternativas.map(a=>a.salida),[[],['permite']]);
  assert.ok(r.alternativas.every(a=>a.cambios.length===1&&a.cambios[0].motivo&&a.cambios[0].hipotetico===true));
  assert.equal(r.vinculante,false);assert.equal(r.ejecutable,false);
  assert.deepEqual(caso,antes);
});

test('límite agotado no certifica unicidad aunque haya encontrado un testigo mínimo provisional',()=>{
  const r=contrafactualesMinimos(casoEjemplo(),{acto,hipotesis:cambios,limiteEvaluaciones:1});
  assert.equal(r.estado,'agotado');assert.equal(r.exhaustivo,false);
  assert.equal(r.evaluaciones,1);assert.equal(r.alternativas.length,1);
  const cero=contrafactualesMinimos(casoEjemplo(),{acto,hipotesis:cambios,limiteEvaluaciones:0});
  assert.equal(cero.estado,'agotado');assert.equal(cero.minCambios,null);
});

test('no posible dentro de las hipótesis permitidas, y rechazo de hechos sin acreditar o cambios de reglas/pruebas',()=>{
  const c=casoEjemplo();
  Object.assign(porId(c.pruebas,'E5'),{admision:'admitida',autentica:true,contradiccion:true});
  Object.assign(porId(c.hechos,'H_ENTREGA'),{valoracion:'probado',estandar:'Estándar sintético',motivo:'Razón de E5'});
  const irrelevante=contrafactualesMinimos(c,{acto,hipotesis:[{hecho:'H_ENTREGA',valor:'refutado',motivo:'Supuesto alternativo'}]});
  assert.equal(irrelevante.estado,'no_posible');assert.equal(irrelevante.exhaustivo,true);
  assert.equal(irrelevante.evaluaciones,1);
  for(const hipotesis of [
    [{hecho:'H_ENTREGA',valor:'probado',motivo:'Pendiente'}],
    [{...cambios[0],pruebas:[]}], [{...cambios[0],reglas:[]}],
    [{...cambios[0],valor:'probado'}], [{...cambios[0],motivo:''}],
    [cambios[0],cambios[0]], [{...cambios[0],hecho:'H_不存在'}],
  ]){
    const r=contrafactualesMinimos(casoEjemplo(),{acto,hipotesis});
    assert.equal(r.estado,'invalido');assert.equal(r.evaluaciones,0);
    assert.deepEqual(r.alternativas,[]);
  }
  assert.equal(contrafactualesMinimos(c,{acto:'no declarado',hipotesis:[]}).estado,'invalido');
  assert.equal(contrafactualesMinimos(c,{acto,hipotesis:[],limiteEvaluaciones:-1}).estado,'invalido');
  assert.equal(mapaActivacion(null).estado,'invalido');
});

// Tres reglas permisivas independientes. Cambiar IDs de reglas aplicables
// no cambia la salida del acto mientras exista al menos un permiso.
test('contraste exhaustivo pequeño: todas las máscaras de requisitos requieren el conjunto mínimo exacto',()=>{
  for(let mascara=1;mascara<8;mascara++){
    const base=casoEjemplo().pruebas[0];
    const hechos=[0,1,2].map(i=>({id:`H${i}`,descripcion:`Supuesto ${i}`,valoracion:'probado',estandar:'Sintético',motivo:`Se acoge E${i}`}));
    const pruebas=hechos.map((h,i)=>({...base,id:`E${i}`,hecho:h.id,signo:'apoya'}));
    const reglas=hechos.flatMap((h,i)=>mascara&(1<<i)?[{id:`R${i}`,fuente:'Norma hipotética',rango:1,requiere:[h.id],excepciones:[],
      efecto:'permite',acto:'Acto',superiores:[],revisada:true}]:[]);
    const caso={marco:'Sintético',partes:['A'],pruebas,hechos,reglas};
    const hipotesis=hechos.map(h=>({hecho:h.id,valor:'refutado',motivo:'Supuesto inverso'}));
    const esperados=hechos.filter((_,i)=>mascara&(1<<i)).map(h=>h.id);
    const r=contrafactualesMinimos(caso,{acto:'Acto',hipotesis});
    assert.equal(r.estado,'unico');
    assert.equal(r.minCambios,esperados.length);
    assert.deepEqual(r.alternativas[0].cambios.map(x=>x.hecho),esperados);
    assert.deepEqual(r.alternativas[0].salida,[]);
    assert.ok(r.exhaustivo);
  }
});
