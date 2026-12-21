import { readFile } from 'node:fs/promises';
import { revisar, construirLean } from '../docs/revision.mjs';

try {
  const entrada=JSON.parse(await new Promise((resolve,reject)=>{
    let s='';
    process.stdin.setEncoding('utf8');
    process.stdin.on('data',c=>{s+=c;if(s.length>200000)reject(new Error());});
    process.stdin.on('end',()=>resolve(s));
    process.stdin.on('error',reject);
  }));
  const recibo=await revisar(entrada);
  const base=await readFile(new URL('../docs/base-revision.txt',import.meta.url),'utf8');
  const reg=await readFile(new URL('../docs/base-registro.txt',import.meta.url),'utf8');
  const lean=await construirLean(recibo,base,reg);
  process.stdout.write(JSON.stringify({recibo,lean}));
} catch {
  process.stderr.write('Solicitud o plantilla no válida.\n');
  process.exitCode=1;
}
