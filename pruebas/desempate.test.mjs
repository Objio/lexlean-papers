import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {escena,contrastarDesempate,medirCoste} from '../docs/desempate.mjs';

const lectura=async()=>JSON.parse(await readFile(new URL('../evidencia/coste-consejo.json',import.meta.url),'utf8'));
test('una permuta del voto presidencial conserva totales y cambia solo el predicado amplio con seis presentes',()=>{
  const a=escena(2,6,true), b=escena(2,6,false);
  assert.deepEqual(a.totales,b.totales);
  assert.equal(a.votos.length,8);
  assert.equal(a.votos.filter((v,i)=>v!==b.votos[i]).length,2);
  assert.equal(a.votos[0],'si');
  assert.equal(b.votos[0],'no');
  assert.equal(a.votos.filter(x=>x==='ausente').length,2);
  assert.equal(a.amplio,true);
  assert.equal(b.amplio,false);
  assert.equal(a.restringido,false);
  assert.equal(b.restringido,false);
  assert.equal(a.umbral,false);
  assert.equal(b.umbral,false);
  assert.equal(escena(1,6,true).amplio,false);
  assert.equal(escena(1,8,true).restringido,true);
  assert.equal(escena(2,8,false).restringido,false);
});
test('rechaza un empate imposible o una convocatoria fuera del modelo',()=>{
  for(const args of [[0,6,true],[2,7,false],[2,6,1],['2',6,true],[1,10,true]])assert.throws(()=>escena(...args));
  assert.throws(()=>medirCoste('voto',false));
  assert.throws(()=>medirCoste('umbral',null));
});
test('el navegador cuenta sus propios grupos y reproduce las seis fronteras',async()=>{
  const registro=await lectura();
  const r=contrastarDesempate(registro);
  assert.equal(r.length,6);
  for(const item of registro.experimentos){
    const v=medirCoste(item.predicado,item.voto_presidencial_observado);
    assert.equal(v.perfiles,8748);
    assert.equal(v.observaciones,item.voto_presidencial_observado?144:88);
    assert.deepEqual(v.frontera,item.frontera.map(p=>[p.abstenciones,p.errores]));
    assert.deepEqual(v.mixtas,item.mixtas);
  }
});
test('un sello alterado, una frecuencia distinta o un punto ausente interrumpen la presentación',async()=>{
  for(const cambiar of [
    r=>r.plan_sha256='1'.repeat(64), r=>r.experimentos.pop(),
    r=>r.experimentos[1]=r.experimentos[0],
    r=>r.experimentos[2].mixtas[0].positivos++,
    r=>r.experimentos[2].frontera.splice(1,1),
    r=>r.experimentos[2].frontera[1].errores++,
    r=>r.experimentos[4].minimo_doble_error_mas_abstenciones=0,
  ]){
    const r=await lectura();
    cambiar(r);
    assert.throws(()=>contrastarDesempate(r));
  }
});

test('la política debe realizar el coste anunciado en todos los grupos ambiguos',async()=>{
  for(const politica of [
    ['abstenerse','abstenerse','abstenerse'], ['rechazar','rechazar'],
    ['rechazar','rechazar','rechazar','rechazar'], ['aprobar','rechazar','rechazar'],
    null, 'abc', [1,0,1], ['rechazar','rechazar',null]
  ]){
    const r=await lectura();
    r.experimentos[2].frontera[0].acciones_mixtas=politica;
    assert.throws(()=>contrastarDesempate(r));
  }
  const alterado=await lectura();
  alterado.experimentos[1].frontera[0].acciones_mixtas=['abstenerse'];
  assert.throws(()=>contrastarDesempate(alterado));
  const alternativa=await lectura();
  alternativa.experimentos[2].frontera[0].acciones_mixtas=['admitir','rechazar','admitir'];
  assert.equal(contrastarDesempate(alternativa).length,6);
});
test('la unidad de análisis, la ponderación y la acción por grupo son condiciones de la cota',async()=>{
  for(const clave of ['decisor','unidad','peso','testigo']){
    const r=await lectura();
    delete r[clave];
    assert.throws(()=>contrastarDesempate(r));
  }
});
