/** Identidades temporales y evidencia declarada. Módulo puro, sin fuentes externas. */

const AMBITO=['jurisdiccion','sujeto','acto','proposicion'];
const REF=['tipo','documento','version','sha256','localizador',...AMBITO];
const OBRA=['tipo','documento','jurisdiccion'];
const EXPRESION=[...OBRA,'version','sha256'];
const PASAJE=[...EXPRESION,'localizador','sujeto','acto','proposicion'];
const EVIDENCIA=['id','fuente','sha256','fecha'];
const texto=v=>typeof v==='string'&&v.trim().length>0;
const objeto=v=>v!==null&&typeof v==='object'&&!Array.isArray(v);
const huella=v=>typeof v==='string'&&/^[0-9a-f]{64}$/i.test(v);
const orden=(a,b)=>a<b?-1:a>b?1:0;
const base={vinculante:false,ejecutable:false};

export function fechaISO(v){
  if(typeof v!=='string'||!/^\d{4}-\d{2}-\d{2}$/.test(v)) return false;
  const [a,m,d]=v.split('-').map(Number);
  const bisiesto=a%4===0&&(a%100!==0||a%400===0);
  const dias=[31,bisiesto?29:28,31,30,31,30,31,31,30,31,30,31];
  return a>=1&&m>=1&&m<=12&&d>=1&&d<=dias[m-1];
}

function proyectar(obj,campos){
  if(!objeto(obj)) return null;
  const entradas=campos.filter(k=>Object.hasOwn(obj,k)).map(k=>{
    const v=obj[k];
    return [k,v===null||['string','number','boolean'].includes(typeof v)?v:'[tipo de dato no admitido]'];
  });
  return Object.fromEntries(entradas);
}

function clave(ref,campos){
  if(!objeto(ref)||!campos.every(k=>k==='sha256'?huella(ref[k]):texto(ref[k]))) return null;
  return campos.map(k=>k==='sha256'?ref[k].toLowerCase():ref[k]);
}

function erroresConsulta(q,campo){
  if(!objeto(q)) return ['Consulta de datos requerida.'];
  const errores=[];
  if(!fechaISO(q.fecha)) errores.push('Fecha de aplicación no válida; use YYYY-MM-DD.');
  if(!fechaISO(q.corte)) errores.push('Fecha de corte no válida; use YYYY-MM-DD.');
  if(!objeto(q.ambito)||!AMBITO.every(k=>texto(q.ambito[k]))) errores.push('Ámbito completo requerido: jurisdicción, sujeto, acto y proposición.');
  if(campo==='registros'&&!texto(q.alias)) errores.push('Alias explícito requerido.');
  if(!Array.isArray(q[campo])) return [...errores,`Lista explícita de ${campo} requerida.`];
  const ids=new Set();
  for(const r of q[campo]){
    if(!objeto(r)||!texto(r.id)){
      errores.push('Cada entrada requiere un identificador.');
      continue;
    }
    if(ids.has(r.id)) errores.push(`Identificador duplicado: ${r.id}.`);
    ids.add(r.id);
    if(campo==='registros'&&!texto(r.alias)) errores.push(`Registro ${r.id}: alias ausente.`);
  }
  return errores;
}

function contexto(q){
  return {...base,fecha:fechaISO(q?.fecha)?q.fecha:null,corte:fechaISO(q?.corte)?q.corte:null,
    ambito:proyectar(q?.ambito,AMBITO)};
}

function traza(r){
  const referencia=proyectar(r.referencia,REF);
  return {
    id:r.id,referencia,intervalo:proyectar(r.intervalo,['desde','hasta']),
    evidencia:proyectar(r.evidencia,EVIDENCIA),
    claveObra:clave(referencia,OBRA),claveExpresion:clave(referencia,EXPRESION),
    clavePasaje:clave(referencia,PASAJE)
  };
}

function intervaloValido(i){
  return objeto(i)&&fechaISO(i.desde)&&Object.hasOwn(i,'hasta')&&
    (i.hasta===null||(fechaISO(i.hasta)&&i.desde<i.hasta));
}

function evidenciaValida(e){
  return objeto(e)&&texto(e.id)&&texto(e.fuente)&&huella(e.sha256)&&fechaISO(e.fecha);
}

function estadoTemporal(r,q){
  const ref=r.referencia;
  if(objeto(ref)){
    const excluido=AMBITO.filter(k=>texto(ref[k])&&ref[k]!==q.ambito[k]);
    if(excluido.length) return {estado:'fuera_ambito',explicacion:`Ámbito distinto en ${excluido.join(', ')}.`};
  }
  if(objeto(r.evidencia)&&fechaISO(r.evidencia.fecha)&&r.evidencia.fecha>q.corte){
    return {estado:'evidencia_futura',explicacion:`Evidencia declarada disponible desde ${r.evidencia.fecha}, posterior al corte ${q.corte}.`};
  }
  const faltantes=[];
  if(!clave(ref,PASAJE)) faltantes.push('referencia íntegra y huella de expresión');
  if(!intervaloValido(r.intervalo)) faltantes.push('intervalo expreso y bien ordenado');
  if(!evidenciaValida(r.evidencia)) faltantes.push('fuente, huella y fecha de evidencia');
  if(faltantes.length) return {estado:'applicability_unknown',explicacion:`Falta acreditar: ${faltantes.join('; ')}.`};
  const {desde,hasta}=r.intervalo;
  const periodo=`[${desde}, ${hasta??'sin término declarado'})`;
  if(q.fecha<desde||(hasta!==null&&q.fecha>=hasta)){
    return {estado:'fuera_intervalo',explicacion:`Fecha ${q.fecha} fuera del intervalo declarado ${periodo}.`};
  }
  return {estado:'aplicable_declarado',explicacion:`Fecha ${q.fecha} dentro del intervalo declarado ${periodo}. Evidencia ${r.evidencia.id} disponible al corte. Vigencia jurídica no verificada.`};
}

/** Evalúa una proposición concreta al tiempo indicado y con información disponible al corte. */
export function evaluarTiempo(q){
  const c=contexto(q);
  const diagnosticos=erroresConsulta(q,'pasajes');
  if(diagnosticos.length) return {...c,estado:'invalido',pasajes:[],tensiones:[],diagnosticos};
  const pasajes=q.pasajes.slice().sort((a,b)=>orden(a.id,b.id)).map(p=>{
    const temporal=estadoTemporal(p,q);
    const sentido=['favorable','restrictiva'].includes(p.sentido)?p.sentido:null;
    const evaluada=sentido===null&&temporal.estado==='aplicable_declarado'
      ?{estado:'applicability_unknown',explicacion:'Sentido de la proposición sin identificar.'}
      :temporal;
    return {...traza(p),sentido,...evaluada};
  });
  const activos=pasajes.filter(p=>p.estado==='aplicable_declarado');
  const favorables=activos.filter(p=>p.sentido==='favorable');
  const restrictivas=activos.filter(p=>p.sentido==='restrictiva');
  const tensiones=favorables.flatMap(a=>restrictivas.map(b=>({
    pasajes:[a.id,b.id],explicacion:'Sentidos favorable y restrictivo coinciden en ámbito, fecha e intervalos declarados. Requiere revisión de las fuentes y su interpretación.'
  })));
  const desconocidos=pasajes.filter(p=>p.estado==='applicability_unknown');
  const estado=tensiones.length?'tension_review':activos.length?'aplicabilidad_declarada':desconocidos.length?'applicability_unknown':'sin_pasajes';
  return {...c,estado,pasajes,tensiones,
    diagnosticos:desconocidos.map(p=>`${p.id}: ${p.explicacion}`)};
}

/** Un alias no es una referencia fija. Exige expresión identificada y respaldada al corte. */
export function resolverExpresion(q){
  const c={...contexto(q),alias:texto(q?.alias)?q.alias:null,referencia:null};
  const errores=erroresConsulta(q,'registros');
  if(errores.length) return {...c,estado:'invalido',candidatos:[],diagnosticos:errores};
  const candidatos=q.registros.slice().sort((a,b)=>orden(a.id,b.id)).map(r=>({
    ...traza(r),alias:r.alias,...(r.alias===q.alias?estadoTemporal(r,q):{estado:'fuera_alias',explicacion:'Alias distinto del solicitado.'})
  }));
  const activos=candidatos.filter(p=>p.estado==='aplicable_declarado');
  const referencias=new Set(activos.map(p=>JSON.stringify(p.clavePasaje)));
  const desconocidos=candidatos.filter(p=>p.estado==='applicability_unknown');
  const ambiguos=desconocidos.filter(p=>!p.clavePasaje||!referencias.has(JSON.stringify(p.clavePasaje)));
  if(referencias.size===1&&!ambiguos.length){
    return {...c,estado:'expresion_fijada',referencia:activos[0].referencia,candidatos,
      diagnosticos:['Referencia fijada a una única expresión y pasaje conforme a la evidencia declarada al corte. La identificación no acredita vigencia jurídica.',
        ...desconocidos.map(p=>`Candidato redundante sin acreditar ${p.id}: ${p.explicacion}`)]};
  }
  const diagnosticos=[];
  if(referencias.size>1) diagnosticos.push('Varias referencias fijadas coinciden en la fecha; el alias es ambiguo.');
  if(referencias.size===0) diagnosticos.push('Ninguna referencia está respaldada para la fecha y el ámbito.');
  if(desconocidos.length) diagnosticos.push(...desconocidos.map(p=>`Candidato sin resolver ${p.id}: ${p.explicacion}`));
  return {...c,estado:'expresion_historica_no_verificada',candidatos,diagnosticos};
}
