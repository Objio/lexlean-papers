import test from 'node:test';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { evaluarCaso, casoEjemplo } from '../docs/casos.mjs';

const porId = (lista, id) => lista.find(item => item.id === id);
function decidido() {
  const caso = casoEjemplo();
  Object.assign(porId(caso.pruebas, 'E5'), { admision: 'admitida', autentica: true, contradiccion: true });
  Object.assign(porId(caso.hechos, 'H_ENTREGA'), {
    valoracion: 'probado', estandar: 'Estándar sintético revisado',
    motivo: 'El juzgador sintético adopta E5, revisado bajo contradicción.',
  });
  return caso;
}

test('caso público sintético de tres partes, conflicto y decisión expresamente condicionada', () => {
  const caso = casoEjemplo();
  assert.deepEqual(caso.partes, ['A','B','C']);
  for (const p of caso.pruebas) assert.equal(p.sha256, createHash('sha256').update(p.documento).digest('hex'));
  const resultado = evaluarCaso(caso);
  assert.equal(resultado.estado, 'parcial');
  assert.equal(porId(resultado.hechos,'H_AVISO').estado, 'probado');
  assert.equal(porId(resultado.hechos,'H_ENTREGA').estado, 'pendiente');
  assert.equal(porId(resultado.reglas,'N_INF').estado, 'desplazada');
  assert.equal(resultado.conflictos.length, 1);
  assert.deepEqual(resultado.consecuencias.map(x=>x.regla), ['N_SUP']);
  assert.equal(resultado.vinculante, false);
  assert.equal(resultado.ejecutable, false);
  const completo = evaluarCaso(decidido());
  assert.equal(completo.estado, 'condicional');
  assert.deepEqual(completo.consecuencias.map(x=>x.regla), ['N_SUP','N_ENTREGA']);
});

test('muchos PDFs y apoyos jamás sustituyen valoración, estándar ni razón del juzgador', () => {
  const caso = decidido();
  const hecho=porId(caso.hechos,'H_AVISO');
  hecho.valoracion='pendiente';
  for(let i=0;i<50;i++) caso.pruebas.push({...caso.pruebas[0],id:'MAS-'+i});
  let r=evaluarCaso(caso);
  assert.equal(porId(r.hechos,'H_AVISO').estado,'pendiente');
  assert.ok(!r.consecuencias.some(x=>x.regla==='N_SUP'));
  hecho.valoracion='probado'; hecho.motivo='';
  r=evaluarCaso(caso);
  assert.equal(porId(r.hechos,'H_AVISO').estado,'pendiente');
  hecho.motivo='Razón hipotética'; hecho.estandar='';
  assert.equal(porId(evaluarCaso(caso).hechos,'H_AVISO').estado,'pendiente');
});

test('gates de evidencia: admisión, autenticidad, contradicción, fundamento, página, huella y medio', () => {
  for (const cambio of [{admision:'pendiente'},{autentica:false},{contradiccion:false},
    {regla:''},{pagina:null},{sha256:''},{medio:''},{documento:''}]) {
    const caso=decidido();
    Object.assign(porId(caso.pruebas,'E5'),cambio);
    const r=evaluarCaso(caso);
    assert.equal(porId(r.hechos,'H_ENTREGA').estado,'pendiente',JSON.stringify(cambio));
    assert.ok(!r.consecuencias.some(x=>x.regla==='N_ENTREGA'));
  }
});

test('la refutación requiere evidencia de signo refuta; las excluidas no prueban ni bloquean', () => {
  const caso=decidido();
  porId(caso.hechos,'H_ENTREGA').valoracion='refutado';
  assert.equal(porId(evaluarCaso(caso).hechos,'H_ENTREGA').estado,'pendiente');
  porId(caso.pruebas,'E5').signo='refuta';
  assert.equal(porId(evaluarCaso(caso).hechos,'H_ENTREGA').estado,'refutado');
  porId(caso.pruebas,'E5').admision='excluida';
  assert.equal(porId(evaluarCaso(caso).hechos,'H_ENTREGA').estado,'pendiente');
});

test('una excepción expresamente probada bloquea; pendiente no equivale a refutada', () => {
  const caso=decidido();
  const hecho=porId(caso.hechos,'H_EXCEPCION');
  hecho.valoracion='pendiente';
  let r=evaluarCaso(caso);
  assert.ok(!r.consecuencias.some(x=>x.acto==='activar envío hipotético'));
  hecho.valoracion='probado'; hecho.motivo='El juzgador sintético adopta E4 como apoyo.'; porId(caso.pruebas,'E4').signo='apoya';
  r=evaluarCaso(caso);
  assert.equal(porId(r.reglas,'N_SUP').estado,'exceptuada');
  assert.ok(r.consecuencias.some(x=>x.regla==='N_INF'));
});

test('rango numérico solo no resuelve oposición, relación expresa y revisada sí', () => {
  const caso=decidido();
  porId(caso.reglas,'N_INF').superiores=[];
  const r=evaluarCaso(caso);
  assert.equal(porId(r.reglas,'N_SUP').estado,'conflicto');
  assert.equal(porId(r.reglas,'N_INF').estado,'conflicto');
  assert.equal(r.conflictos[0].estado,'sin_resolver');
  assert.ok(!r.consecuencias.some(x=>x.acto==='activar envío hipotético'));
  assert.ok(r.consecuencias.some(x=>x.regla==='N_ENTREGA'));
  porId(caso.reglas,'N_INF').superiores=['N_SUP'];
  porId(caso.reglas,'N_SUP').revisada=false;
  assert.ok(!evaluarCaso(caso).consecuencias.some(x=>x.acto==='activar envío hipotético'));
});

test('referencias ausentes, IDs duplicados, jerarquía inversa y ciclos fallan de forma cerrada', () => {
  for (const mutar of [
    c=>{c.pruebas[0].parte='Z'}, c=>{c.pruebas[0].hecho='no-existe'},
    c=>{c.hechos.push({...c.hechos[0]})}, c=>{c.reglas[0].requiere.push('no-existe')},
    c=>{c.reglas[1].superiores=['no-existe']}, c=>{c.reglas[0].superiores=['N_INF']},
    c=>{c.reglas[1].rango=1},
  ]) {
    const c=decidido();mutar(c);const r=evaluarCaso(c);
    assert.equal(r.estado,'invalido'); assert.deepEqual(r.consecuencias,[]); assert.ok(r.diagnosticos.length);
  }
});

test('arbitrario número de partes, determinismo e independencia de la entrada', () => {
  const c=decidido();c.partes.push('D','E','F','G');
  c.pruebas[0].parte='G';const before=structuredClone(c);
  const a=evaluarCaso(c),b=evaluarCaso(c);
  assert.deepEqual(a,b);
  assert.deepEqual(c,before);
  assert.notEqual(a.estado,'invalido');
  assert.deepEqual(evaluarCaso(null).consecuencias,[]);
});

test('normaliza espacios y caja del acto y no presenta jerarquía resuelta si su superior sigue en conflicto', () => {
  const c=decidido();
  const inferior=porId(c.reglas,'N_INF');
  inferior.acto='  ACTIVAR   envío hipotético  ';
  c.reglas.push({...inferior,id:'N_ALTERNA',rango:1,superiores:[],acto:'activar envío hipotético'});
  const r=evaluarCaso(c);
  assert.equal(porId(r.reglas,'N_SUP').estado,'conflicto');
  assert.equal(porId(r.reglas,'N_INF').estado,'desplazada');
  assert.ok(r.conflictos.some(x=>x.estado==='potencial'));
  assert.ok(!r.consecuencias.some(x=>['N_SUP','N_INF','N_ALTERNA'].includes(x.regla)));
});

// Ensayos adicionales de invariantes.
{

const porId=(xs,id)=>xs.find(x=>x.id===id);
const EFECTOS=['permite','prohibe','obliga'];
const ESTADOS=['probado','refutado','pendiente'];
const fixture=casoEjemplo().pruebas[0];

function pequeno(estados, efectos, enlaces, excepciones=[[],[],[]]) {
  return {
    marco:'Modelo sintético finito',partes:['A','B','C'],
    hechos:estados.map((valoracion,i)=>({
      id:`H${i}`,descripcion:`Supuesto sintético ${i}`,valoracion,
      estandar:'Cotejo hipotético',motivo:`Razón expresa sobre E${i}.`,
    })),
    pruebas:estados.map((estado,i)=>({
      ...fixture,id:`E${i}`,parte:['A','B','C'][i],hecho:`H${i}`,
      signo:estado==='refutado'?'refuta':'apoya',
    })),
    reglas:efectos.map((efecto,i)=>({
      id:`R${i}`,fuente:`Fuente ficticia ${i}`,rango:i+1,requiere:[`H${i}`],
      excepciones:excepciones[i],efecto,acto:'Acto sintético',superiores:enlaces[i],revisada:true,
    })),
  };
}

test('oposición probatoria exige trazabilidad de razón favorable y contraria cuando se cierra el hecho',()=>{
  const c=casoEjemplo(),h=porId(c.hechos,'H_AVISO');
  h.motivo='Una razón genérica.';
  const pendiente=evaluarCaso(c);
  assert.equal(porId(pendiente.hechos,'H_AVISO').estado,'controvertido');
  assert.deepEqual(porId(pendiente.hechos,'H_AVISO').soportes,['E1','E3']);
  assert.deepEqual(porId(pendiente.hechos,'H_AVISO').refutaciones,['E2']);
  assert.ok(!pendiente.consecuencias.some(x=>x.regla==='N_SUP'));
  h.motivo='Se menciona E10 y E20, que son referencias distintas.';
  assert.equal(porId(evaluarCaso(c).hechos,'H_AVISO').estado,'controvertido');
  h.motivo='Razón sintética: se acoge [E1] y se rechaza [E2] tras contradicción.';
  const decidido=evaluarCaso(c);
  assert.equal(porId(decidido.hechos,'H_AVISO').estado,'probado');
  assert.ok(porId(decidido.hechos,'H_AVISO').explicacion.includes(h.motivo));
  h.valoracion='refutado'; h.motivo='Se acoge [E2] frente a [E1].';
  assert.equal(porId(evaluarCaso(c).hechos,'H_AVISO').estado,'controvertido');
  h.motivo='Se acoge [E2] frente a [E1] y [E3].';
  assert.equal(porId(evaluarCaso(c).hechos,'H_AVISO').estado,'refutado');
});

test('identificación ausente del acto invalida una evaluación de conflictos',()=>{
  const c=casoEjemplo();c.reglas[0].acto='';
  const r=evaluarCaso(c);
  assert.equal(r.estado,'invalido');assert.deepEqual(r.consecuencias,[]);
  assert.ok(r.diagnosticos.some(d=>d.includes('N_SUP')));
});

test('la revisión de una excepción y la aplicación de superior son condiciones independientes',()=>{
  const c=pequeno(['probado','probado','pendiente'],['prohibe','permite','permite'],[[],['R0'],['R1']],[['H2'],[],[]]);
  let r=evaluarCaso(c);
  assert.equal(porId(r.reglas,'R0').estado,'pendiente');
  assert.ok(!r.consecuencias.some(x=>x.acto==='Acto sintético'));
  porId(c.hechos,'H2').valoracion='probado';
  r=evaluarCaso(c);
  assert.equal(porId(r.reglas,'R0').estado,'exceptuada');
  assert.equal(porId(r.reglas,'R1').estado,'aplicable_condicional');
  assert.ok(r.consecuencias.every(x=>x.efecto!=='prohibe'));
});

test('la jerarquía transitiva conserva la prioridad a través de una regla intermedia inactiva',()=>{
  const c=pequeno(['probado','refutado','probado'],['prohibe','permite','obliga'],[[],['R0'],['R1']]);
  const r=evaluarCaso(c);
  assert.equal(porId(r.reglas,'R1').estado,'no_aplica');
  assert.equal(porId(r.reglas,'R2').estado,'desplazada');
  assert.ok(porId(r.reglas,'R2').explicacion.includes('R0'));
  assert.deepEqual(r.consecuencias.map(x=>x.regla),['R0']);
  porId(c.hechos,'H0').valoracion='refutado';porId(c.pruebas,'E0').signo='refuta';
  const inactiva=evaluarCaso(c);
  assert.equal(porId(inactiva.reglas,'R0').estado,'no_aplica');
  assert.deepEqual(inactiva.consecuencias.map(x=>x.regla),['R2']);
  porId(c.reglas,'R1').revisada=false;
  assert.equal(porId(evaluarCaso(c).reglas,'R2').estado,'pendiente');
});

test('mismos perfiles con regla de rango diferente, sin vínculo explícito, son conflicto',()=>{
  const c=pequeno(['probado','probado','refutado'],['prohibe','permite','obliga'],[[],[],[]]);
  const a=evaluarCaso(c);
  assert.equal(porId(a.reglas,'R0').estado,'conflicto');
  assert.equal(porId(a.reglas,'R1').estado,'conflicto');
  assert.deepEqual(a.consecuencias,[]);
  c.reglas[1].superiores=['R0'];
  assert.deepEqual(evaluarCaso(c).consecuencias.map(x=>x.regla),['R0']);
});

test('duplicados, ciclos y listas de dependencia ausentes se declaran inválidos',()=>{
  const c=pequeno(['probado','probado','probado'],['prohibe','permite','obliga'],[[],['R0'],['R1']]);
  for(const mutar of [
    x=>x.partes.push('A'),x=>x.pruebas.push({...x.pruebas[0]}),
    x=>x.reglas.push({...x.reglas[0]}),x=>{x.reglas[0].requiere=undefined;},
    x=>{x.reglas[0].excepciones=undefined;},x=>x.reglas[1].superiores.push('R0'),
    x=>{x.reglas[0].superiores=['R2'];},
  ]){
    const x=structuredClone(c);mutar(x);const r=evaluarCaso(x);
    assert.equal(r.estado,'invalido');assert.deepEqual(r.consecuencias,[]);
    assert.ok(r.diagnosticos.length);
  }
  c.reglas[0].superiores=['R2'];
  assert.ok(evaluarCaso(c).diagnosticos.some(x=>x.includes('Ciclo')));
});

test('enumeración exhaustiva: 2187 configuraciones, sin efectos incompatibles ni resultados sin requisitos',()=>{
  const jerarquias=[[[],[],[]],[[],['R0'],['R1']],[[],['R0'],['R0','R1']]];
  let n=0;
  for(const a of ESTADOS)for(const b of ESTADOS)for(const c of ESTADOS)
  for(const x of EFECTOS)for(const y of EFECTOS)for(const z of EFECTOS)
  for(const enlaces of jerarquias){
    const caso=pequeno([a,b,c],[x,y,z],enlaces);
    const r=evaluarCaso(caso);n++;
    assert.notEqual(r.estado,'invalido');
    assert.equal(r.vinculante,false);assert.equal(r.ejecutable,false);
    const efectos=new Set(r.consecuencias.map(k=>k.efecto));
    assert.ok(!(efectos.has('prohibe')&&(efectos.has('permite')||efectos.has('obliga'))));
    for(const k of r.consecuencias){
      const regla=porId(caso.reglas,k.regla);
      assert.ok(regla.requiere.every(id=>porId(r.hechos,id).estado==='probado'));
      assert.ok(regla.excepciones.every(id=>porId(r.hechos,id).estado==='refutado'));
      assert.equal(porId(r.reglas,k.regla).estado,'aplicable_condicional');
    }
    const inverso=evaluarCaso({...caso,reglas:[...caso.reglas].reverse()});
    assert.deepEqual([...inverso.consecuencias.map(k=>k.regla)].sort(),[...r.consecuencias.map(k=>k.regla)].sort());
  }
  assert.equal(n,2187);
});

}

test('una relación de prioridad queda limitada al sujeto y acto comunes, incluso en el paso intermedio',()=>{
  const a=casoEjemplo();
  const base={...a.reglas[1],acto:'Acto sintético'};
  a.reglas=[
    {...base,id:'R0',rango:1,efecto:'prohibe',superiores:[]},
    {...base,id:'R1',rango:2,superiores:['R0']},
    {...base,id:'R2',rango:3,superiores:['R1']},
  ];
  a.reglas[1].acto='Otro acto sin relación';
  const r=evaluarCaso(a);
  assert.equal(r.estado,'invalido');
  assert.deepEqual(r.consecuencias,[]);
  assert.ok(r.diagnosticos.some(x=>x.includes('R1') && x.includes('R0') && /acto/i.test(x)));
  a.reglas[1].acto='  ACTO  SINTÉTICO ';
  assert.deepEqual(evaluarCaso(a).consecuencias.map(c=>c.regla),['R0']);
});

test('una comparación requiere la misma fecha de aplicación cuando el asunto está fechado',()=>{
  const a=casoEjemplo();
  for(const r of a.reglas)r.fechaAplicacion='2024-02-29';
  assert.deepEqual(evaluarCaso(a).consecuencias.map(x=>x.regla),['N_SUP']);
  for(const fecha of ['2025-02-28','2025-02-29','2024-2-29','',undefined,7]){
    a.reglas[1].fechaAplicacion=fecha;
    const r=evaluarCaso(a);assert.equal(r.estado,'invalido',String(fecha));
    assert.deepEqual(r.consecuencias,[]);
    assert.ok(r.diagnosticos.some(x=>/fecha/i.test(x)));
  }
  delete a.reglas[1].fechaAplicacion;
  assert.deepEqual(evaluarCaso(a).consecuencias,[]);
  a.reglas[1].fechaAplicacion='2024-02-29';
  a.reglas[2].fechaAplicacion='2024-06-30';
  assert.deepEqual(evaluarCaso(a).consecuencias.map(x=>x.regla),['N_SUP']);
});

test('diagnosticar expresamente una condición y su negación dentro de la misma regla',()=>{
  const a=casoEjemplo();
  a.reglas[0].excepciones.push('H_AVISO');
  const r=evaluarCaso(a);
  assert.equal(r.estado,'invalido');
  assert.deepEqual(r.consecuencias,[]);
  assert.ok(r.diagnosticos.some(x=>x.includes('H_AVISO')&&x.includes('N_SUP')&&/excep/i.test(x)));
});

test('no inferir una prelación numérica ni página a partir de enteros sin precisión',()=>{
  const a=casoEjemplo();a.reglas[0].rango=2**53;a.reglas[1].rango=2**54;
  assert.equal(evaluarCaso(a).estado,'invalido');
  const b=casoEjemplo();b.pruebas[3].pagina=2**53;
  assert.deepEqual(evaluarCaso(b).consecuencias,[]);
});

// Tabla de «resolver» en formal/Activacion.lean para premisas sin controversia.
test('las 27 combinaciones de dos reglas y tres prioridades suspenden incluso una oposición subordinada pendiente',()=>{
  const estados=['probado','refutado','pendiente'];
  let n=0;
  for(const a of estados)for(const b of estados)for(const prioridad of [0,1,2]){
    const caso=casoEjemplo();
    const regla=(id,i,efecto)=>({
      id,fuente:'Supuesto didáctico '+id,rango:prioridad===i?1:2,revisada:true,
      superiores:prioridad && prioridad!==i?['R'+prioridad]:[],requiere:['H'+i],excepciones:[],
      efecto,acto:'Autorizar el acto de la parte A',
    });
    caso.reglas=[regla('R1',1,'permite'),regla('R2',2,'prohibe')];
    caso.hechos=[a,b].map((v,i)=>({id:'H'+(i+1),descripcion:'H'+(i+1),valoracion:v,
      estandar:'Supuesto',motivo:'Conforme a E'+(i+1)+' en el escenario.'}));
    caso.pruebas=caso.pruebas.slice(0,2).map((p,i)=>({...p,hecho:'H'+(i+1),signo:[a,b][i]==='refutado'?'refuta':'apoya'}));
    const r=evaluarCaso(caso);
    assert.notEqual(r.estado,'invalido');
    const activa=a==='pendiente'||b==='pendiente'?0:a===b?(a==='probado'?prioridad:0):a==='probado'?1:2;
    assert.deepEqual(r.consecuencias.map(x=>x.regla),activa?['R'+activa]:[],[a,b,prioridad].join('/'));
    n++;
  }
  assert.equal(n,27);
});

test('el punto final cierra una cita aislada y conserva los sufijos de identificador',()=>{
  const c=casoEjemplo(),h=c.hechos[0];
  h.valoracion='refutado';
  for(const final of ['E3.', 'E3. Se examinaron ambas posiciones.', 'E3.\nMotivación explícita.']){
    h.motivo='E2 prevalece sobre E1 y '+final;
    assert.equal(evaluarCaso(c).hechos[0].estado,'refutado',final);
  }
  for(const sufijo of ['.2','.A','-1','_x','0.', '.-1']){
    h.motivo='E2 prevalece sobre E1 y E3'+sufijo;
    assert.equal(evaluarCaso(c).hechos[0].estado,'controvertido',sufijo);
  }
  c.pruebas.push({...c.pruebas[2],id:'E3.'});
  h.motivo='E2 prevalece sobre E1 y E3.';
  assert.equal(evaluarCaso(c).hechos[0].estado,'controvertido');
});
