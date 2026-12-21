import {censo} from '../docs/censo.mjs';
import {createHash} from 'node:crypto';
import {readFile} from 'node:fs/promises';
import test from 'node:test';
import assert from 'node:assert/strict';

const plan=JSON.parse(await readFile(new URL('../plan/procedencia-v1.json',import.meta.url),'utf8'));
const hash=t=>createHash('sha256').update(t).digest('hex');

test('el puente coincide con las dos huellas exploratorias, carácter por carácter',()=>{
  const filas=censo();
  assert.equal(filas.length,240);
  for(const [i,digest] of plan.contraste.objetivos.entries()){
    const tabla=filas.map(f=>[f.perfil,f.estados,hash(i?f.goals:f.goals.split('\n').slice(0,2).join('\n'))]);
    assert.equal(hash(JSON.stringify(tabla)),digest);
  }
});
