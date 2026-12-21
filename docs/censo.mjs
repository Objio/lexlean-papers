// Enumeración en el orden fijado por el plan. Sin lectura de expedientes.
import { PERFILES } from './anclas.mjs';
import { evaluar } from './revision.mjs';

function* producto(n){
  if(!n){yield [];return;}
  for(const x of [true,false,null,'absent'])
    for(const resto of producto(n-1))yield [x,...resto];
}

export function censo(){
  const filas=[];
  for(const perfil of Object.keys(PERFILES).sort()){
    const {rule}=PERFILES[perfil];
    const posiciones=rule.requires.concat(rule.exceptions).sort();
    for(const estados of producto(posiciones.length)){
      const facts=Object.fromEntries(posiciones.map((p,i)=>[p,estados[i]]).filter(([,x])=>x!=='absent'));
      const r=evaluar(perfil,facts);
      filas.push({perfil,estados,...r});
    }
  }
  return filas;
}
