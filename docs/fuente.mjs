import {resolverReferencias} from './remisiones.mjs';
export {referenciasExpresas,limitesLiteral} from './remisiones.mjs';
import {cotejarComplemento} from './disposiciones.mjs';
export {desglosar,selloDisposiciones} from './disposiciones.mjs';
import { segmentar, lectura } from './segmentos.mjs';
import { compilar } from './puente.mjs';

const ORIGENES = new Map([
  ['0f4da013601cbb9dda0cd6ec7695611180ec0d1af51550041ed67875f56dcaa3','Constitución RD · 2024'],
  ['bbaaf90ebad6bf2dfb23aa64fb8562bcd92460a7ddb2101a2da5edc310813b6b','Extracto didáctico · art. 69.10'],
]);
const limit = 70 * 1024 * 1024;
export async function huella(bytes) {
  const hash = await crypto.subtle.digest('SHA-256',bytes);
  return [...new Uint8Array(hash)].map(n=>n.toString(16).padStart(2,'0')).join('');
}
export async function archivoPDF(file) {
  if(!file || !file.size || file.size > limit) throw Error('Elige un PDF de hasta 70 MB para la lectura local.');
  const bytes = new Uint8Array(await file.arrayBuffer());
  if (!new TextDecoder('latin1').decode(bytes.slice(0,1024)).includes('%PDF-'))
    throw Error('El archivo no tiene cabecera PDF. Comprueba su formato.');
  const sha = await huella(bytes);
  const pdfjs = await import('./pdfjs/pdf.min.mjs');
  pdfjs.GlobalWorkerOptions.workerSrc = new URL('./pdfjs/pdf.worker.min.mjs',import.meta.url).href;
  const tarea=pdfjs.getDocument({data:bytes,isEvalSupported:false,enableXfa:false,
    useWasm:false,useWorkerFetch:false,maxImageSize:16000000,stopAtErrors:false,
    standardFontDataUrl:new URL('./pdfjs/standard_fonts/',import.meta.url).href});
  try {
    const pdf=await tarea.promise;
    return {pdf,sha};
  } catch(e) {
    await tarea.destroy().catch(()=>{});
    if(e?.name==='PasswordException') throw Error('El PDF está protegido. Selecciona una copia autorizada sin contraseña.');
    throw Error('No se pudo abrir este PDF. Verifica que el archivo esté completo.');
  }
}

// Orden de lectura declarado por el PDF. Un cambio de línea conserva las anclas de artículo y numeral.
export function extraerTexto(items) {
  const lineas=[];
  let y, xFinal=0, linea='', tam=0;
  const cerrar = () => { if(linea.trim()) lineas.push(linea.trim()); linea=''; y=undefined; xFinal=0; };
  for(const item of items) {
    if(typeof item.str!=='string' || !item.transform) continue;
    const x=item.transform[4], ny=item.transform[5];
    const h = Math.abs(item.height)||tam||10;
    if(y!==undefined && Math.abs(ny-y)>Math.max(3,h*.67)) cerrar();
    const superior = y!==undefined && ny>y+1.3 && h<tam*.86 && /^\d+$/.test(item.str.trim()) && /art[ií]culo\s*\d+$/i.test(linea);
    if(linea && x>xFinal+.9 && !superior) linea+=' ';
    if(superior) linea+=item.str.trim().replace(/\d/g,n=>'⁰¹²³⁴⁵⁶⁷⁸⁹'[+n]);
    else { linea+=item.str; if (item.str.trim()) {y=ny; tam=h;} }
    xFinal=x+item.width;
    if(item.hasEOL) cerrar();
  }
  cerrar();return lineas.join('\n');
}

export function procedencia(sha) {
  if(!/^[0-9a-f]{64}$/.test(sha) || typeof sha!=='string')throw Error('La huella del PDF es inválida.');
  const rotulo=ORIGENES.get(sha);
  if(!rotulo)return {clase:'desconocida',completa:false,paginaReferencia:null};
  if(rotulo.startsWith('Extracto'))return {clase:'extracto',completa:false,paginaReferencia:24};
  return {clase:'edicion_conocida',completa:true,paginaReferencia:null};
}

// La descripción editorial de una competencia o de una definición no equivale
// a un permiso. Se exige escoger a mano una traducción si no hay correspondencia.
export function efectoPropuesto(recibo,senal) {
  if(recibo?.status==='candidate'){
    const operadores=new Map([['ban','prohibe'],['duty','obliga'],['permission','permite'],['prohibition','prohibe']]);
    return operadores.get(recibo.rule?.operator)??'';
  }
  return ['obliga','permite','prohibe'].includes(senal)?senal:'';
}

export async function preparar(t,sha,numero) {
  const lecturaRef=procedencia(sha).clase!=='desconocida' && !t.ambiguo && !t.nota;
  const norma=lecturaRef?'CONSTITUCION-2024':'PDF-'+sha;
  const fragment={norma,localizador:t.ref,texto:t.texto};
  const avisos=[];
  if(t.nota)avisos.push('Llamada de nota junto al identificador. Cotejar la numeración.');
  if(t.ambiguo)avisos.push('Identificador repetido. Separar las ediciones o capítulos.');
  if(t.ref.startsWith('p.'))avisos.push('Sin encabezado de artículo reconocido. Se conserva la página.');
  const extenso=[...t.texto].length>16000;
  if(extenso)avisos.push('Supera el máximo del compilador. Se conserva el texto sin truncar y queda pendiente dividirlo.');
  const recibo=extenso?null:await compilar(fragment);
  const propuesta=lectura(t.texto);
  const senal=({'prohibición':'prohibe','obligación':'obliga','facultad':'permite'})[propuesta.modalidad];
  const signo=efectoPropuesto(recibo,senal)||null;
  const notaModalidad=recibo?.status==='candidate' && !signo?
    'La modalidad de la fuente requiere una traducción expresa antes de atribuirle un efecto.':null;
  const borrador={
    schema:'lexleanrd.propuesta/1',
    fuente:{sha256:sha,localizador:t.ref,inicio:t.pagina,fin:t.fin},
    signo, notaModalidad, sujeto:null, acto:null, vigencia:'desconocida',
    condiciones:propuesta.condiciones,excepciones:propuesta.excepciones,
    remisiones:propuesta.remisiones,
    pendientes:['identidad y edición','competencia','vigencia','ámbito','sujeto','acto',
      'modalidad','supuesto','excepciones','prelación','revisión humana'],
    aplicable:false,prueba:null,
  };
  return {id:'S'+numero,pagina:t.pagina,fin:t.fin,fragment,propuesta,borrador,recibo,avisos};
}

export async function prepararDisposicion(t,sha,folio) {
  const registro=await preparar(t,sha,0);
  // El analizador léxico conserva sus señales, pero no fija el operador.
  // Cualquier nuevo perfil formal requiere revisar este contrato.
  if(registro.recibo?.status!=='abstain'||registro.recibo.reason!=='unmapped'||
     registro.recibo.admitted!==false||registro.recibo.binding!==false||
     registro.recibo.proof_ref!==null||registro.recibo.program.length||registro.recibo.rule!==null){
    throw Error('La disposición tiene una lectura no prevista. Revisa el perfil del PDF.');
  }
  registro.id=t.ref;
  registro.nombre=t.nombre;
  registro.ubicacion={desde:t.desde,hasta:t.hasta,folio,pasaje_sha256:t.pasaje_sha256};
  registro.borrador.signo=null;
  registro.borrador.notaModalidad='La señal lingüística requiere interpretación. Falta revisar alcance temporal y efecto.';
  return registro;
}

export async function complementar(tramos,sha,folios) {
  const lectura=await cotejarComplemento(tramos,sha,folios);
  if(!lectura)return null;
  const disposiciones=await Promise.all(lectura.pasajes.map(t=>prepararDisposicion(t,sha,t.folio)));
  return {disposiciones,desglose:{schema:'lexleanrd.disposiciones/1',lineas:lectura.lineas}};
}

export function folioImpreso(texto) {
  const inicial=texto.trimStart().split(/\r?\n/u,1)[0].trim();
  const coincidencia=/^[-–—]\s*([1-9]\d{0,3})\s*[-–—]$/u.exec(inicial);
  return coincidencia?Number(coincidencia[1]):null;
}

export async function convertir(pdf,sha,notificar,cancelada) {
  const paginas=[], vacias=[];
  let caracteres=0;
  if(pdf.numPages>1200)throw Error('Divide el PDF en bloques de hasta 1.200 páginas para esta versión.');
  for(let n=1;n<=pdf.numPages;n++){
    if(cancelada())throw new Error('Cancelado');
    const page=await pdf.getPage(n);
    const texto=extraerTexto((await page.getTextContent()).items);
    if (!texto.trim()) vacias.push(n);
    caracteres+=texto.length;
    if(caracteres>5200000)throw Error('El texto excede la capacidad de esta sesión. Divide el PDF y vuelve a intentarlo.');
    paginas.push(texto);
    page.cleanup();
    notificar('Leyendo página '+n+' de '+pdf.numPages);
  }
  const sin_clasificar=[];
  const trozos=segmentar(paginas,sin_clasificar);
  if(trozos.length>10000)throw Error('Se superó el límite de segmentos. Selecciona una parte del documento.');
  const salida={
    schema:'lexleanrd.documento/1',sha256:sha, paginas:pdf.numPages, sin_texto:vacias, sin_clasificar,
    folios_impresos:paginas.map(folioImpreso),
    identificacion:procedencia(sha),
    origen:ORIGENES.get(sha)||'Documento local sin identificar',estado:'revisión',binding:false,admitted:false,proof_ref:null,
    alcance:'Exportación de lectura. La extracción puede omitir encabezados o columnas. Revise el PDF. Las reglas requieren revisión humana.',
    segmentos:[]
  };
  for(let n=0;n<trozos.length;n++) {
    if(cancelada())throw Error('Cancelado');
    salida.segmentos.push(await preparar(trozos[n],sha,n+1));
    if(n%40===0)notificar('Preparando pasaje '+(n+1)+' de '+trozos.length);
  }
  if(cancelada())throw Error('Cancelado');
  const adicional=await complementar(sin_clasificar,sha,salida.folios_impresos);
  if(cancelada())throw Error('Cancelado');
  if(adicional){
    await resolverReferencias(adicional.disposiciones,salida.segmentos,paginas);
    if(cancelada())throw Error('Cancelado');
    Object.assign(salida,adicional);
  }
  return salida;
}
