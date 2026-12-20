import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import * as fuente from '../docs/fuente.mjs';

const plan=JSON.parse(await readFile(new URL('../plan/disposiciones-v1.json',import.meta.url)));
const nombres=['Primera','Segunda','Tercera','Cuarta','Quinta','Sexta','Séptima','Octava','Novena','Décima'];
function tramo(pagina,desde,lineas){
  return {pagina,desde,hasta:desde+lineas.length-1,texto:lineas.join('\n')};
}
function muestra(){
  const items=nombres.map((o,i)=>o+': Cláusula de prueba '+(i+1)+'.');
  return [
    tramo(1,2,['PREÁMBULO','Introducción de prueba.']),
    tramo(2,2,['TÍTULO I','DE LA ASAMBLEA']),
    tramo(3,4,['CAPÍTULO II','DE LAS DISPOSICIONES TRANSITORIAS',...items.slice(0,7)]),
    tramo(4,2,[...items.slice(7),'DISPOSICIÓN FINAL','Disposición final: Para este ensayo,',
              'se requiere revisión.','DADA Y PROCLAMADA en sesión.']),
    tramo(5,2,['Suscripciones de prueba.'])
  ];
}
test('los once identificadores no colisionan con artículos, folios ni ordinales internos',()=>{
  assert.equal(typeof fuente.desglosar,'function');
  const t=muestra(), orig=structuredClone(t);
  const r=fuente.desglosar(t);
  assert.deepEqual(t,orig);
  assert.deepEqual(r.pasajes.map(x=>x.ref),plan.unidades.map(p=>p.id));
  assert.equal(r.pasajes[0].texto,'Primera: Cláusula de prueba 1.');
  assert.equal(r.pasajes.at(-1).texto,'Disposición final: Para este ensayo, se requiere revisión.');
  assert.deepEqual(r.pasajes.map(x=>x.pagina),[3,3,3,3,3,3,3,4,4,4,4]);
  assert.deepEqual([r.pasajes.at(-1).desde,r.pasajes.at(-1).hasta],[6,7]);
  assert.equal(r.pasajes.some(p=>p.texto.includes('PROCLAMADA')),false);
  assert.deepEqual(r.lineas,{preambulo:2,rubricas:5,transitorias:10,final:2,cierre:2});
});
test('ni una palabra dentro del cuerpo ni una referencia citada abren otra disposición',()=>{
  const t=muestra();
  t[2].texto=t[2].texto.replace('Primera:','Primera: Si aparece Segunda: en el texto,');
  const r=fuente.desglosar(t);
  assert.equal(r.pasajes.length,11);
  assert.ok(r.pasajes[0].texto.includes('Segunda:'));
});
test('un ordinal ausente, repetido o desordenado impide certificar el conjunto',()=>{
  for(const valor of ['','Séptima:','Quinta:','Primera:']){
    const t=muestra();
    t[2].texto=t[2].texto.replace('Tercera:',valor);
    assert.throws(()=>fuente.desglosar(t),/disposici|orden/i);
  }
});
test('límites ausentes, título alterado y líneas superpuestas detienen el cotejo',()=>{
  const cambios=[
    t=>t[2].texto=t[2].texto.replace('DE LAS DISPOSICIONES TRANSITORIAS','TÍTULO II'),
    t=>t[3].texto=t[3].texto.replace('DISPOSICIÓN FINAL','OTRO TEXTO'),
    t=>t[3].texto=t[3].texto.replace('DADA Y PROCLAMADA','Texto ajeno'),
    t=>t[3].texto=t[3].texto.replace('Disposición final:','Glosa:'),
    t=>t[3].pagina=t[2].pagina,
    t=>t[3].hasta++,
    t=>t[2].desde=0,
    t=>t[4].texto='Décima: Duplicada.',
    t=>t[1].texto=t[1].texto.replace('DE LA ASAMBLEA','Artículo 1. Dato suelto')
  ];
  for(const cambiar of cambios){
    const t=muestra();cambiar(t);
    assert.throws(()=>fuente.desglosar(t),/disposici|orden|tramo|rúbrica/i);
  }
});
test('la forma documental nunca identifica por sí sola la edición ni releva del cotejo de bytes',async()=>{
  const t=muestra();
  assert.equal(typeof fuente.complementar,'function');
  for(const sha of ['0'.repeat(64),'bbaaf90ebad6bf2dfb23aa64fb8562bcd92460a7ddb2101a2da5edc310813b6b']){
    assert.equal(await fuente.complementar(t,sha,[]),null);
  }
  await assert.rejects(()=>fuente.complementar(t,plan.documento,[]),/cotejo|disposici/i);
});
test('un texto sin cotejo de edición no puede producir un signo por su mera redacción',async()=>{
  const x={ref:'DT01',texto:'Primera: Se prohíbe usar el modelo.',pagina:3,fin:3};
  const r=await fuente.prepararDisposicion(x,plan.documento,5);
  assert.equal(r.borrador.signo,null);
  assert.equal(r.borrador.aplicable,false);
  assert.equal(r.recibo.status,'abstain');
  assert.equal(r.recibo.proof_ref,null);
  assert.equal(r.recibo.admitted,false);
  assert.deepEqual(r.recibo.program,[]);
});
test('el control de la edición se vincula a cada huella y no a un único recuento',async()=>{
  const {referencias}=await import('../docs/disposiciones.mjs');
  assert.deepEqual(referencias(),plan.unidades);
  const copy=referencias();
  copy[0].id='Otro';
  assert.deepEqual(referencias(),plan.unidades);
  assert.equal(new Set(plan.unidades.map(x=>x.sha256)).size,11);
  assert.equal(plan.antes.lineas,712);
  assert.equal(plan.antes.tramos,103);
  const hash=createHash('sha256').update(JSON.stringify(plan.unidades)).digest('hex');
  assert.equal(hash,fuente.selloDisposiciones);
});
