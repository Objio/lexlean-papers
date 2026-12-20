import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFile } from 'node:fs/promises';
import { compilar } from '../docs/puente.mjs';
import { ANCLAS, PERFILES } from '../docs/anclas.mjs';

const base = {
  norma: 'CONSTITUCION-2024',
  localizador: '69.10',
  texto: '10) Las normas del debido proceso se aplicarán a toda clase de actuaciones judiciales y administrativas.',
};

test('el pasaje coincide con el numeral que se ve en la página 24', async () => {
  const r = await compilar(base);
  assert.equal(r.status, 'candidate');
  assert.equal(r.locator.article, base.localizador);
  assert.equal(r.locator.page, 24);
  assert.equal(r.locator.passage_sha256, createHash('sha256').update(base.texto).digest('hex'));
  assert.equal(r.rule.review_state,'proposed');
  assert.equal(r.rule.temporal_status,'unknown');
  assert.equal(r.binding, false);
  assert.equal(r.admitted, false);
  assert.equal(r.proof_ref, null);
  assert.equal(r.schema, 'rd.review-ir/1');
  assert.ok(!JSON.stringify(r).includes(base.texto));
  assert.deepEqual(r, await compilar({...base}));
});

test('espacios y NFC conservan el pasaje, la entrada bruta tiene huella propia', async () => {
  const r = await compilar(base);
  const s = await compilar({...base, texto: base.texto.normalize('NFD').replace(' ', '\n  ')});
  assert.deepEqual(r.locator,s.locator);
  assert.notEqual(r.input_sha256,s.input_sha256);
  assert.notEqual(r.compile_run_id,s.compile_run_id);
});

test('alterar una negación, el numeral, el tipo o la versión no autoriza la lectura', async () => {
  for(const [cambio, motivo] of [
    [{texto:base.texto.replace('se aplicarán','no se aplicarán')},'text_mismatch'],
    [{texto:base.texto.slice(0,-1)},'text_mismatch'],
    [{localizador:'69.6'},'text_mismatch'],
    [{norma:'CONSTITUCION-2015'},'unmapped'],
    [{norma:'DECRETO-137-11'},'unmapped'],
    [{norma:'LEY-107-13'},'quarantine'],
    [{localizador:'278'},'quarantine'],
  ]) {
    const r=await compilar({...base, ...cambio});
    assert.equal(r.status,'abstain');
    assert.equal(r.reason,motivo);
    assert.deepEqual(r.program,[]);
    for(const clave of ['source','rule','proof_ref','locator','edition']) assert.equal(r[clave],null);
  }
});

test('contrato cerrado, sin claves combinadas ni atributos ajenos',async()=>{
  for(const dato of [null, [], {'localizador,norma,texto':'valor'}, {...base,admitted:true},
    {...base,texto:'\ud800'}, {...base,norma:'a'.repeat(101)}, {...base,texto:' '.repeat(10)},
    {...base,texto:'X'.repeat(16001)}, {...base,localizador:69.10}]) {
    await assert.rejects(compilar(dato),TypeError);
  }
});

test('la entrada se congela antes de la primera espera',async()=>{
  const f={...base};
  const promesa=compilar(f);
  f.texto='Valor posterior';
  assert.deepEqual(await promesa,await compilar(base));
});

test('el recibo no permite cambiar perfiles ni el programa de otra consulta',async()=>{
  const r=await compilar(base);
  r.rule.review_state='otro';
  r.program.length=0;
  assert.equal((await compilar(base)).rule.review_state,'proposed');
  for (const [n,p] of Object.entries(PERFILES)){
    const a=ANCLAS.filter(f=>f.norma===base.norma && f.localizador===n);
    assert.equal(a.length,1);
    assert.equal(p.locator.passage_sha256,a[0].sha256);
  }
  assert.equal(Object.keys(PERFILES).length,9);
  const esquema=JSON.parse(await readFile(new URL('../contratos/review.schema.json',import.meta.url)));
  assert.ok(esquema.oneOf.length>1);
});

test('un catálogo alterado se detiene antes de entregar una regla',async()=>{
  const a=ANCLAS.find(f=>f.norma===base.norma && f.localizador===base.localizador);
  const original=a.sha256;
  try{
    a.sha256='0'.repeat(64);
    await assert.rejects(compilar(base), /manifiesto/);
  }finally{a.sha256=original}
});

test('una mutación concurrente del perfil no debe contaminar un recibo',async()=>{
  const f=PERFILES[base.localizador].rule;
  const valor=f.review_state;
  const pendiente=compilar(base);
  try{
    f.review_state='aprobada';
    const r=await pendiente;
    assert.equal(r.rule.review_state,'proposed');
  }finally{f.review_state=valor}
});

test('no acepta accesores, símbolos ni propiedades ocultas como entrada de documento',async()=>{
  for(const f of [{...base, get texto(){ return base.texto }},
    {...base,[Symbol('privado')]:true},Object.defineProperty({...base},'aprobada',{value:true})]){
    await assert.rejects(compilar(f),TypeError);
  }
});
