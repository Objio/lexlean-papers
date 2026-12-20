// Perfil documental limitado a la edición identificada. Nunca decide vigencia.
const unidades = [
  {"id":"DT01","pagina":76,"folio":78,"desde":13,"hasta":16,"caracteres":309,"sha256":"7516b0d8313c4866b075338fb744a2845919d9d84f2e4a0f64c45e05aeba7988"},
  {"id":"DT02","pagina":76,"folio":78,"desde":17,"hasta":20,"caracteres":285,"sha256":"0afd433955902a451af0d3557a003a702573e48bd6bb34088590421d4e5b3f5f"},
  {"id":"DT03","pagina":76,"folio":78,"desde":21,"hasta":23,"caracteres":217,"sha256":"7c0c80dcf9b7538f0dd7162b981f1461e378755698d054e669ea6fc050b4960a"},
  {"id":"DT04","pagina":76,"folio":78,"desde":24,"hasta":26,"caracteres":236,"sha256":"80a08f03543c73c55890c31a2ac2c20cf4456581b1e29a03b5a3ca9cbeaef7f7"},
  {"id":"DT05","pagina":76,"folio":78,"desde":27,"hasta":29,"caracteres":263,"sha256":"409c023ea1f944a0e76c89f0f73c4690c2e7358d09ee5a8fe6f5727f64b32080"},
  {"id":"DT06","pagina":76,"folio":78,"desde":30,"hasta":31,"caracteres":161,"sha256":"9f06c5c07028769de3e30fdace3e104bdafc2361882786f9c9cfc26e70edacc9"},
  {"id":"DT07","pagina":76,"folio":78,"desde":32,"hasta":34,"caracteres":205,"sha256":"42b26f71fcc27c30c56eaaf19e3d748af13880ed2f5ebfc624b760a4a8d7d7ee"},
  {"id":"DT08","pagina":77,"folio":79,"desde":2,"hasta":4,"caracteres":223,"sha256":"8524133850c4d4f6d88e5798b13ef628e408bd04c2354dc76943eb0bb05df4f1"},
  {"id":"DT09","pagina":77,"folio":79,"desde":5,"hasta":8,"caracteres":307,"sha256":"7a4805df53a6da61942e24534932fa08cfb4824eb5f11ba260ea2f10ea9caa78"},
  {"id":"DT10","pagina":77,"folio":79,"desde":9,"hasta":10,"caracteres":164,"sha256":"9fd704963e0529ac66cd8abb45103ad4b6b0bb6251fa6032c8a7b75b9f251eb0"},
  {"id":"DF","pagina":77,"folio":79,"desde":12,"hasta":13,"caracteres":158,"sha256":"792aeac674877e5964e58a690f21abeec4052bc110b2cf82820a3594149a592e"}
];
export const selloDisposiciones='0fe4b741c94df044416a415f2e79584643b6754e04886ed9af3e6d47049e41aa';
export const edicionConstitucional='0f4da013601cbb9dda0cd6ec7695611180ec0d1af51550041ed67875f56dcaa3';
const selloTramos='fe2c09620b08b619162c81578c5020e8dccc6d35791ee10f7b3d7e3028fc5f8e';
const ordinales=['Primera','Segunda','Tercera','Cuarta','Quinta','Sexta','Séptima','Octava','Novena','Décima'];
const error=()=>{throw Error('El cotejo de las disposiciones del PDF falló. Revisa edición, orden y límites de los tramos.');};
export function referencias(){return structuredClone(unidades);}

function lineasOrdenadas(tramos){
  if(!Array.isArray(tramos)||!tramos.length)error();
  const filas=[];
  let anterior=0,fin=0;
  for(const t of tramos){
    if(!t||Object.keys(t).sort().join(',')!=='desde,hasta,pagina,texto')error();
    const {pagina,desde,hasta,texto}=t;
    if(typeof texto!=='string'||![pagina,desde,hasta].every(n=>Number.isSafeInteger(n)&&n>0)
       ||pagina<anterior||(pagina===anterior&&desde<=fin))error();
    const lineas=texto.split('\n');
    if(hasta!==desde+lineas.length-1)error();
    lineas.forEach((l,i)=>{
      const valor=l.normalize('NFC').replace(/\s+/gu,' ').trim();
      if(!valor)error();
      filas.push({pagina,linea:desde+i,valor});
    });
    anterior=pagina;fin=hasta;
  }
  return filas;
}

// Analiza la estructura en orden. La identificación de la edición y del texto
// se efectúa por separado. Las líneas de cierre nunca se devuelven como reglas.
export function desglosar(tramos){
  const filas=lineasOrdenadas(tramos);
  const lineas={preambulo:0,rubricas:0,transitorias:0,final:0,cierre:0};
  const pasajes=[];
  if(filas[0].valor!=='PREÁMBULO')error();
  let zona='preambulo',activo=null,anterior='';
  for(const {pagina,linea,valor} of filas){
    const numero=ordinales.findIndex(o=>valor.startsWith(o+': '));
    const ultima=valor.startsWith('Disposición final: ');
    if(zona==='preambulo'&&pagina!==filas[0].pagina)zona='rubricas';
    if(zona==='rubricas'){
      if(valor!==valor.toLocaleUpperCase('es'))error();
      lineas.rubricas++;
      if(valor==='DE LAS DISPOSICIONES TRANSITORIAS'){
        if(anterior!=='CAPÍTULO II')error();
        zona='transitorias';
      }
      anterior=valor;
      continue;
    }
    if(valor==='DISPOSICIÓN FINAL'){
      if(zona!=='transitorias'||pasajes.length!==ordinales.length)error();
      lineas.rubricas++;zona='final';activo=null;continue;
    }
    if(/^DADA Y PROCLAMADA\b/u.test(valor)){
      if(zona!=='final'||!activo)error();
      zona='cierre';activo=null;
    }
    if(numero!==-1||ultima){
      if(ultima?(zona!=='final'||activo):(zona!=='transitorias'||numero!==pasajes.length))error();
      const ref=ultima?'DF':'DT'+String(numero+1).padStart(2,'0');
      activo={ref,pagina,fin:pagina,desde:linea,hasta:linea,texto:valor,
        nombre:ultima?'Disposición final':'Transitoria '+ordinales[numero].toLocaleLowerCase('es')};
      pasajes.push(activo);
    }else if(zona==='transitorias'||zona==='final'){
      if(!activo||activo.pagina!==pagina||linea!==activo.hasta+1)error();
      activo.texto+=' '+valor;
      activo.hasta=linea;
    }
    lineas[zona]++;
  }
  if(zona!=='cierre'||pasajes.length!==unidades.length||
      Object.values(lineas).reduce((a,b)=>a+b,0)!==filas.length)error();
  return {pasajes,lineas};
}

async function sha(texto){
  const hash=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(texto));
  return Array.from(new Uint8Array(hash),x=>x.toString(16).padStart(2,'0')).join('');
}

export async function cotejarComplemento(tramos,shaPDF,folios){
  if(shaPDF!==edicionConstitucional)return null;
  // Inmovilizar todas las entradas antes de ceder el control.
  const {pasajes,lineas}=desglosar(tramos);
  const serial=JSON.stringify(tramos,['desde','hasta','pagina','texto']);
  const impresos=folios.slice();
  if(await sha(serial)!==selloTramos||await sha(JSON.stringify(unidades))!==selloDisposiciones)error();
  for(const [i,t] of pasajes.entries()){
    const u=unidades[i];
    const huella=await sha(t.texto);
    if(t.ref!==u.id||t.pagina!==u.pagina||t.desde!==u.desde||t.hasta!==u.hasta||
      impresos[t.pagina-1]!==u.folio||[...t.texto].length!==u.caracteres||huella!==u.sha256)error();
    t.pasaje_sha256=huella;
    t.folio=u.folio;
  }
  return {pasajes,lineas};
}
