/** Puente local para el comprobador. La CLI de Python valida el JSON antes de invocarlo. */
import {readFile} from 'node:fs/promises';
import {compilarDerivacion,solicitudEjemplo} from '../docs/derivacion.mjs';

const leer=path=>readFile(new URL('../'+path,import.meta.url),'utf8');
const [base,nucleo,activacion]=await Promise.all(['docs/base-lean.txt','formal/Nucleo.lean','formal/Activacion.lean'].map(leer));
if(!activacion.startsWith('import Nucleo\n')||base!==nucleo+'\n'+activacion.slice('import Nucleo\n'.length)){
  throw new Error('La plantilla no reproduce la edición de los módulos Lean.');
}
async function solicitud(){
  if(process.argv[2]==='--ejemplo')return solicitudEjemplo();
  let datos='';
  process.stdin.setEncoding('utf8');
  for await(const trozo of process.stdin){
    datos+=trozo;
    if(datos.length>8000000)throw new Error('Tamaño excedido');
  }
  return JSON.parse(datos);
}
const resultado=await compilarDerivacion(await solicitud(),base);
process.stdout.write(JSON.stringify(resultado));
