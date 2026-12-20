import test from 'node:test';
import assert from 'node:assert/strict';
import { evaluarTiempo, resolverExpresion } from '../docs/tiempo.mjs';

const ambito={jurisdiccion:'Jurisdicción sintética',sujeto:'Sujeto A',acto:'Acto X',proposicion:'Cuestión 1'};
const referencia=(version='v1',especial={})=>({
  tipo:'norma ficticia',documento:'Obra sintética A',version,sha256:version==='v1'?'1'.repeat(64):'2'.repeat(64),
  localizador:'Pasaje 1',...ambito,...especial
});
const evidencia=(id,fecha='2025-01-01')=>({id:`ev-${id}`,fuente:'Fuente didáctica declarada',sha256:'f'.repeat(64),fecha});
const intervalo=(desde,hasta)=>({desde,hasta});
const pasaje=(id,sentido,version,periodo,especial={})=>({
  id,referencia:referencia(version),sentido,intervalo:periodo,evidencia:evidencia(id),...especial
});
const E1=pasaje('E1','favorable','v1',intervalo('2025-01-01','2025-01-05'));
const E2=pasaje('E2','restrictiva','v2',intervalo('2025-01-05','2025-01-10'));
const E3=pasaje('E3','favorable','v2',null);
const consulta=(fecha,pasajes,corte='2025-01-20',a=ambito)=>({fecha,corte,ambito:a,pasajes});
const estados=r=>Object.fromEntries(r.pasajes.map(p=>[p.id,p.estado]));

test('sucesión exacta de expresiones, sin tensión por los extremos semiabiertos',()=>{
  for(const [fecha,e1,e2] of [
    ['2025-01-04','aplicable_declarado','fuera_intervalo'],
    ['2025-01-05','fuera_intervalo','aplicable_declarado'],
    ['2025-01-10','fuera_intervalo','fuera_intervalo'],
  ]){
    const resultado=evaluarTiempo(consulta(fecha,[E1,E2]));
    assert.deepEqual(estados(resultado),{E1:e1,E2:e2});
    assert.deepEqual(resultado.tensiones,[]);
    assert.equal(resultado.estado,fecha==='2025-01-10'?'sin_pasajes':'aplicabilidad_declarada');
    assert.equal(resultado.vinculante,false);
    assert.ok(resultado.pasajes.every(p=>p.explicacion&&p.sentido));
  }
});

test('superposición genuina conserva ambos sentidos en revisión; incógnita independiente',()=>{
  const favorable=pasaje('E2-F','favorable','v2',intervalo('2025-01-05',null));
  const q=consulta('2025-01-05',[E1,E2,E3,favorable]);
  const antes=structuredClone(q);
  const resultado=evaluarTiempo(q);
  assert.deepEqual(estados(resultado),{E1:'fuera_intervalo',E2:'aplicable_declarado',E3:'applicability_unknown','E2-F':'aplicable_declarado'});
  assert.equal(resultado.estado,'tension_review');
  assert.equal(resultado.tensiones.length,1);
  assert.deepEqual(new Set(resultado.tensiones[0].pasajes),new Set(['E2','E2-F']));
  assert.deepEqual(q,antes);
  const invertido=evaluarTiempo({...q,pasajes:q.pasajes.slice().reverse()});
  assert.deepEqual(invertido,resultado);
  const independiente=evaluarTiempo(consulta('2025-01-05',[E2,E3]));
  assert.equal(independiente.estado,'aplicabilidad_declarada');
  assert.deepEqual(independiente.tensiones,[]);
});

test('intervalo abierto expresamente respaldado y corte temporal de evidencia',()=>{
  const abierto=pasaje('AB','favorable','v1',intervalo('2025-01-01',null));
  const futuro=pasaje('FUT','restrictiva','v2',intervalo('2025-01-05',null),{evidencia:evidencia('FUT','2025-01-21')});
  const sinHasta=pasaje('H','restrictiva','v2',{desde:'2025-01-01'});
  const sinEvidencia=pasaje('SE','restrictiva','v2',intervalo('2025-01-01',null),{evidencia:null});
  const r=evaluarTiempo(consulta('2025-01-20',[abierto,futuro,sinHasta,sinEvidencia]));
  assert.deepEqual(estados(r),{AB:'aplicable_declarado',FUT:'evidencia_futura',H:'applicability_unknown',SE:'applicability_unknown'});
  assert.deepEqual(r.tensiones,[]);
  assert.equal(r.estado,'aplicabilidad_declarada');
  assert.equal(evaluarTiempo(consulta('2025-01-20',[abierto,futuro],'2025-01-21')).estado,'tension_review');
});

test('ámbito exacto de jurisdicción, sujeto, acto y proposición; obra y expresión identificadas',()=>{
  const fuera=['jurisdiccion','sujeto','acto','proposicion'].map(k=>pasaje(k,'favorable','v2',intervalo('2025-01-05',null),{referencia:referencia('v2',{[k]:'Otro ámbito'})}));
  const incompleto=pasaje('sin-huella','favorable','v2',intervalo('2025-01-05',null),{referencia:referencia('v2',{sha256:''})});
  const r=evaluarTiempo(consulta('2025-01-05',[E2,...fuera,incompleto]));
  assert.deepEqual(r.tensiones,[]);
  assert.ok(fuera.every(p=>estados(r)[p.id]==='fuera_ambito'));
  assert.equal(estados(r)['sin-huella'],'applicability_unknown');
  const trazado=r.pasajes.find(p=>p.id==='E2');
  assert.deepEqual(trazado.referencia,E2.referencia);
  assert.deepEqual(trazado.intervalo,E2.intervalo);
  assert.deepEqual(trazado.evidencia,E2.evidencia);
});

test('fechas inválidas, inversiones, duplicados y sentido indeterminado',()=>{
  for(const [id,periodo] of [
    ['inv',intervalo('2025-02-01','2025-01-01')],['vacio',intervalo('2025-01-05','2025-01-05')],
    ['feb',intervalo('2025-02-29',null)],['format',intervalo('2025-1-1',null)]]){
    const r=evaluarTiempo(consulta('2025-01-05',[pasaje(id,'restrictiva','v2',periodo)]));
    assert.equal(r.estado,'applicability_unknown');
    assert.ok(r.pasajes[0].explicacion);
  }
  assert.equal(evaluarTiempo(consulta('2025-01-05',[E1,E1])).estado,'invalido');
  assert.equal(evaluarTiempo(consulta('2025-00-05',[E1])).estado,'invalido');
  assert.equal(evaluarTiempo(consulta('2025-01-05',[E1],'2025-02-30')).estado,'invalido');
  assert.equal(evaluarTiempo(consulta('2025-01-05',[{...E2,sentido:''}])).estado,'applicability_unknown');
  assert.equal(evaluarTiempo(consulta('2025-01-05',[E2],'2025-01-20',{...ambito,proposicion:''})).estado,'invalido');
  assert.equal(evaluarTiempo(consulta('2024-02-29',[pasaje('L','favorable','v1',intervalo('2024-02-29',null))])).estado,'aplicabilidad_declarada');
});

const alias='pasaje-sintetico';
const registro=({sentido,...p})=>({...p,alias});
const resolver=(fecha,registros,corte='2025-01-20')=>resolverExpresion({alias,fecha,corte,ambito,registros});

test('un alias se fija a expresión y localizador distintos según fecha, sin inferir vigencia',()=>{
  for(const [fecha,esperada] of [['2025-01-04',E1],['2025-01-05',E2]]){
    const r=resolver(fecha,[registro(E1),registro(E2)]);
    assert.equal(r.estado,'expresion_fijada');assert.deepEqual(r.referencia,esperada.referencia);
    assert.equal(r.vinculante,false);
    assert.ok(r.candidatos.every(c=>c.explicacion));
  }
  assert.equal(resolver('2025-01-10',[registro(E1),registro(E2)]).estado,'expresion_historica_no_verificada');
});

test('alias con expresiones superpuestas, incompletas o fuera del corte queda sin fijación inequívoca',()=>{
  const superpuesto=registro(pasaje('S','favorable','v1',intervalo('2025-01-05',null)));
  const futuro={...registro(E2),evidencia:evidencia('F','2025-01-21')};
  const incompleto={...registro(E2),referencia:{...E2.referencia,version:''}};
  const desconocidoDistinto={...registro(E3),referencia:referencia('v1')};
  for(const registros of [[registro(E2),superpuesto],[futuro],[incompleto],[registro(E2),desconocidoDistinto]]){
    const r=resolver('2025-01-05',registros);
    assert.equal(r.estado,'expresion_historica_no_verificada');assert.equal(r.referencia,null);
  }
  const repetido={...registro(E2),id:'E2-corroborada',evidencia:evidencia('E2-corroborada')};
  assert.equal(resolver('2025-01-05',[registro(E2),repetido]).estado,'expresion_fijada');
  assert.equal(resolver('2025-01-05',[registro(E2),registro(E3)]).estado,'expresion_fijada');
  assert.equal(resolver('2025-01-05',[registro(E2),{...futuro,id:'F',referencia:referencia('v1')}]).estado,'expresion_fijada');
  const distintaObra={...registro(E2),id:'otra-obra',referencia:{...E2.referencia,documento:'Obra B'}};
  assert.equal(resolver('2025-01-05',[registro(E2),distintaObra]).estado,'expresion_historica_no_verificada');
  assert.equal(resolver('2025-01-05',[registro(E2),registro(E2)]).estado,'invalido');
});

test('la traza distingue dato malformado de final abierto expreso y conserva la identificación exacta',()=>{
  const invalido=pasaje('I','restrictiva','v2',intervalo('2025-01-01',0));
  const valido=pasaje('V','favorable','v2',intervalo('2025-01-01',null));
  const r=evaluarTiempo(consulta('2025-01-05',[invalido,valido]));
  assert.equal(r.pasajes[0].estado,'applicability_unknown');
  assert.equal(r.pasajes[0].intervalo.hasta,0);
  assert.equal(r.pasajes[1].intervalo.hasta,null);
  assert.deepEqual(r.pasajes[1].claveObra,['norma ficticia','Obra sintética A','Jurisdicción sintética']);
  assert.deepEqual(r.pasajes[1].claveExpresion,[...r.pasajes[1].claveObra,'v2','2'.repeat(64)]);
  assert.deepEqual(r.pasajes[1].clavePasaje,[...r.pasajes[1].claveExpresion,'Pasaje 1','Sujeto A','Acto X','Cuestión 1']);
  assert.equal(evaluarTiempo(consulta('2025-01-05',[{...E2,evidencia:{...E2.evidencia,sha256:'incompleta'}}])).estado,'applicability_unknown');
});

test('el control de fecha civil se comparte entre el editor y el verificador',async()=>{
  const {fechaISO}=await import('../docs/tiempo.mjs');
  for (const fecha of ['2024-02-29','2000-02-29','0001-01-01'])assert.equal(fechaISO(fecha),true);
  for (const fecha of ['1900-02-29','2023-02-29','2024-06-31','0000-12-12','2024-01-01T00:00Z','basura','',null])assert.equal(fechaISO(fecha),false);
});
