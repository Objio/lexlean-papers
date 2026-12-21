// Consume exclusivamente las nueve entradas previamente cotejadas contra el PDF.
import {readFile} from 'node:fs/promises';
import { censo } from '../docs/censo.mjs';
import { revisar, construirLean } from '../docs/revision.mjs';

let stdin='';
process.stdin.setEncoding('utf8');
for await(const bloque of process.stdin)stdin+=bloque;
const entradas=JSON.parse(stdin);
const [base,reg]=await Promise.all(['base-revision.txt','base-registro.txt'].map(n=>
  readFile(new URL('../docs/'+n,import.meta.url),'utf8')));
const salida=[];
for(const f of censo()){
  const facts=Object.fromEntries(f.positions.map((k,i)=>[k,f.estados[i]]).filter(([,v])=>v!=='absent'));
  const r=await revisar({...entradas[f.perfil],facts});
  const lean=await construirLean(r,base,reg);
  if(!lean.endsWith(r.goals+'\n'+r.resguardo+'\n'))throw new Error('Plantilla divergente');
  salida.push(r);
}
process.stdout.write(JSON.stringify(salida));
