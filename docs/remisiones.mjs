// Enlaces documentales para las disposiciones cotejadas en una sola edición.
// Cada ancla tiene su propia huella. Una coincidencia léxica no activa reglas.
const esperados = {
  "DT01": {
    "ref": "81",
    "pagina": 28,
    "fin": 28,
    "sha256": "b79c9636291927adaea3dd111e3a1a4fdddad9336cba5bc51eb83657685a5807"
  },
  "DT02": {
    "ref": "128.2",
    "pagina": 39,
    "fin": 40,
    "sha256": "21546e3dcc6482409f87eb645a332c8acbb223d2c80e52ba09ebb20973e1f5dd"
  },
  "DT05": {
    "ref": "209",
    "pagina": 61,
    "fin": 61,
    "sha256": "510e4f9045acc4aff7ac0e76e08f4709958c361e77a0f9b3a34a21466b1c35b6"
  },
  "DT06": {
    "ref": "272",
    "pagina": 74,
    "fin": 75,
    "sha256": "047375d4aa6f80d3de1eef116cc47b82ef6475288bc7562f7277f92b18db46fb"
  },
  "DT07": {
    "ref": "274",
    "pagina": 75,
    "fin": 75,
    "sha256": "6c3f18b9d12b489ff2539e693e83094d0af35bcd492a9bbf80bebfad33733fd4"
  }
};
const firmaLiteral='0ad9f258f49bddc6dc0bf02424b67a5c748c7cf938a90383bafe18b9854c5ec7';

export function referenciasExpresas(texto){
  const refs=[];
  for(const m of texto.matchAll(/(?<!\p{L})artículo\s+([1-9]\d*)\b/giu)){
    const resto=texto.slice(m.index+m[0].length);
    const n=/^,\s*numeral\s+([1-9]\d*)\)/iu.exec(resto);
    if(!n&&/^,?\s*(?:numeral|literal)\b/iu.test(resto))throw Error('Falta el numeral de la remisión.');
    const sufijo=resto.slice(n?.[0].length||0);
    const l=/^,\s*literal\s+([a-zñ])\)/iu.exec(sufijo);
    if(!l&&/^,?\s*literal\b/iu.test(sufijo))throw Error('Falta el literal de la remisión.');
    refs.push({articulo:m[1],numeral:n?.[1]??null,literal:l?.[1]?.toLowerCase()??null});
  }
  return refs;
}

export function limitesLiteral(texto,letra){
  const etiquetas=[...texto.matchAll(/(?<!\S)([a-zñ])\)\s+/gu)];
  const coincidencias=etiquetas.filter(x=>x[1]===letra);
  if(coincidencias.length!==1)throw Error('No se puede localizar un único literal.');
  const ini=coincidencias[0], siguiente=etiquetas[etiquetas.indexOf(ini)+1];
  const trozo=texto.slice(ini.index,siguiente?.index).trimEnd();
  return {inicio:ini.index, fin:ini.index+trozo.length};
}

const normal=t=>t.normalize('NFC').replace(/\s+/gu,' ').trim();
async function sha(t){
  const b=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(normal(t)));
  return Array.from(new Uint8Array(b),v=>v.toString(16).padStart(2,'0')).join('');
}
function fallo(){throw Error('No se pudo cotejar una remisión del PDF. Verifica los límites del pasaje.');}

export async function resolverReferencias(disposiciones,segmentos,paginas){
  for(const d of disposiciones){
    const t=d.fragment.texto;
    d.marcas_temporales=[...t.matchAll(/(?:en un plazo no mayor de|a partir de)\s+[^,.]+/giu)].map(m=>m[0]);
    d.enlaces=[];
    const menciones=referenciasExpresas(t);
    const ancla=esperados[d.id];
    if(menciones.length!==(ancla?1:0))fallo();
    if(!ancla)continue;
    const {articulo,numeral,literal}=menciones[0];
    const localizador=articulo+(numeral?'.'+numeral:'');
    if(localizador!==ancla.ref||literal!==(d.id==='DT02'?'d':null))fallo();
    const candidatos=segmentos.filter(s=>s.fragment.norma==='CONSTITUCION-2024'&&s.fragment.localizador===localizador);
    if(candidatos.length!==1)fallo();
    const destino=candidatos[0], cuerpo=destino.fragment.texto;
    if(destino.pagina!==ancla.pagina||destino.fin!==ancla.fin||await sha(cuerpo)!==ancla.sha256)fallo();
    const enlace={...menciones[0],localizador,pagina:destino.pagina,fin:destino.fin,
      destino_sha256:ancla.sha256,intervalo:null,tipo:'remision_textual',activa:false};
    if(literal){
      const limites=limitesLiteral(cuerpo,literal);
      const cita=cuerpo.slice(limites.inicio,limites.fin);
      if(await sha(cita)!==firmaLiteral)fallo();
      const coincidencias=[];
      for(let i=destino.pagina;i<=destino.fin;i++){
        const plana=normal(paginas[i-1]);
        if(plana.includes(cita)){
          if(plana.indexOf(cita)!==plana.lastIndexOf(cita))fallo();
          coincidencias.push(i);
        }
      }
      if(coincidencias.length!==1)fallo();
      enlace.pagina=enlace.fin=coincidencias[0];
      enlace.intervalo={...limites,unidad:'UTF-16',fin_exclusivo:true,sha256:firmaLiteral};
      d.avisos.push('La Constitución de 2002 también se menciona. Su texto exige una fuente distinta.');
    }
    d.enlaces.push(enlace);
  }
}
