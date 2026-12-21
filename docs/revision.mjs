// Proyección cerrada de nueve perfiles. Los textos del PDF nunca son instrucciones.
import { PERFILES } from './anclas.mjs';
import { compilar } from './puente.mjs';
import { huella } from './fuente.mjs';

const CATALOGO=structuredClone(PERFILES);
const BASE='9e319cf7cebd044a6e94091126ffcfde894ac4c88bef43430c937eddaf382879';
const REGISTRO='61d44114e2647d38c7e932af5c75100a011282a82a2d95626a5e596845a8f40b';
const PDF='0f4da013601cbb9dda0cd6ec7695611180ec0d1af51550041ed67875f56dcaa3';
const EXTRACTO='bbaaf90ebad6bf2dfb23aa64fb8562bcd92460a7ddb2101a2da5edc310813b6b';
// Tuplas del recorrido de referencia. La página del original procede del perfil.
const PASAJE={
  '112':['S300','cbef7f67dcfdaa42901dcdf5010f1599c8043cd77d9679aa56de14f0511f9f91'],
  '113':['S301','345d43df0ef6157dd10ba3dd14276cd33ce057324085c9cba50393960f4a5b61'],
  '188':['S482','b7abefabd8f8a213aebbd1357e4c7ef628e1de9eaab3e238647bf80bd56bae4f'],
  '26.2':['S56','6b915fabf380ab2dd5abbf4895b5dce9befa4ade6e885f0ea582736d7cb0608d'],
  '69.6':['S209','ddbaf330cf7a47de5eb6d2ef21715031aab2a320a369984f78d1b0779463f6bf'],
  '69.10':['S213','cb2f5374002f5891eca5281d32c0fd9ae84988faec285efb0441a761983dae10'],
  '74.3':['S221','7cc84257b1dc3803dfabe5f60e73f8162f78fa1f7fbfa7a85158d2d45b49ef78'],
  '138.2':['S349','ad43a4e5bdb1b92178ac6356940bb36717587946d385c7180d9d8249353ab492'],
  '185.2':['S477','40d5db605ab40f40662b95606832c183449f388efe3b4698ccf03d36b0ddb340'],
};
const CONTROLES={
  binary_identity:'binaryIdentity',folio_sequence:'folioSequence',temporal_review:'temporalReview',
  applicability:'applicability',independent_interpretation:'independentInterpretation',
  instance_proof:'instanceCertificate',
};
const NOMBRES={
  "materia_organica": "materia de ley orgánica",
  "materia_ordinaria": "materia de ley ordinaria",
  "asunto_ante_tribunal": "asunto ante el tribunal",
  "excepcion_de_constitucionalidad": "excepción de constitucionalidad",
  "actuacion_judicial_o_administrativa": "actuación judicial o administrativa",
  "procedimiento_para_acto_administrativo": "procedimiento para un acto administrativo",
  "persona_interesada": "persona interesada",
  "excepcion_legal_aplicable": "excepción legal aplicable",
  "tratado": "tratado internacional",
  "antes_de_ratificacion_legislativa": "fase anterior a la ratificación legislativa",
  "instrumento_ddhh": "instrumento de derechos humanos",
  "suscripcion_rd": "suscripción por la República Dominicana",
  "ratificacion_rd": "ratificación por la República Dominicana",
  "convenio_ratificado": "convenio ratificado",
  "norma_vigente": "vigencia de la norma",
  "publicacion_oficial": "publicación oficial",
  "declaracion_forzada_contra_si": "declaración forzada contra sí"
};
const valor=v=>v===true?'Tri.yes':v===false?'Tri.no':'Tri.unknown';
const etiqueta=v=>v===true?'supported':v===false?'blocked':'open';
const sello=t=>huella(new TextEncoder().encode(t));
const revisarError=()=>{throw new TypeError('Datos de revisión incompatibles con este perfil o archivo.');};

function objeto(x,campos){
  if(!x || typeof x!=='object' || ![Object.prototype,null].includes(Object.getPrototypeOf(x)))revisarError();
  const claves=Reflect.ownKeys(x);
  if(campos && (claves.length!==campos.length || campos.some(c=>!Object.hasOwn(x,c))))revisarError();
  for(const c of claves){
    const p=Object.getOwnPropertyDescriptor(x,c);
    if(typeof c!=='string'||!p.enumerable||!Object.hasOwn(p,'value'))revisarError();
  }
  return claves;
}
function canon(x){
  if(Array.isArray(x)){
    if(Reflect.ownKeys(x).length!==x.length+1)revisarError();
    return '['+Array.from(x,canon).join(',')+']';
  }
  if(x===null||typeof x==='string'||typeof x==='boolean'||Number.isSafeInteger(x))return JSON.stringify(x);
  const claves=objeto(x);
  return '{'+claves.sort().map(k=>JSON.stringify(k)+':'+canon(x[k])).join(',')+'}';
}
const digest=x=>sello(canon(x));

export function nombre(id){
  if(!Object.hasOwn(NOMBRES,id))revisarError();
  return NOMBRES[id];
}
export function describir(t){
  const emite={satisfied:'se cumple en el supuesto',blocks:'bloquea esta vía',
    absent:'no se aportó',unknown:'se declaró desconocida'};
  const n=nombre(t.premise_id);
  return n[0].toUpperCase()+n.slice(1)+' '+emite[t.state]+'.';
}
export function resumen(r){
  return {open:'Faltan datos para evaluar la vía.',blocked:'Una condición impide activar esta vía.',
    supported:'Se cumplen las condiciones de este perfil.'}[r.model_result];
}

function preparar(perfil,facts){
  if(typeof perfil!=='string'||!Object.hasOwn(CATALOGO,perfil))revisarError();
  const p=CATALOGO[perfil];
  const req=p.rule.requires,exc=p.rule.exceptions;
  const orden=[...req,...exc];
  const positions=[...orden].sort();
  const claves=objeto(facts);
  if(!orden.length || orden.length>24 || new Set(orden).size!==orden.length ||
    claves.some(k=>!orden.includes(k) || (facts[k]!==null && typeof facts[k]!=='boolean')))revisarError();
  const trace=orden.map(premise_id=>{
    const presente=Object.hasOwn(facts,premise_id);
    const assumed=presente?facts[premise_id]:null;
    const expected=req.includes(premise_id);
    return {premise_id,expected,assumed,state:!presente?'absent':assumed===null?'unknown':
      assumed===expected?'satisfied':'blocks', revision_id:p.revision_id};
  });
  const directo=trace.some(x=>x.state==='blocks')?false:trace.every(x=>x.state==='satisfied')?true:null;
  const valores=positions.map(k=>Object.hasOwn(facts,k)?facts[k]:null);
  const datos=trace.map(t=>[positions.indexOf(t.premise_id),t.expected]);
  return {trace,positions,directo,valores,datos,programa:p.program};
}

// El árbol nace de los requisitos con signo. La pila se toma del programa publicado.
function proyectar({trace,positions,directo,valores,datos,programa}){
  const expr=datos.map(([i,positivo])=>positivo?'(.atom '+i+')':'(.neg (.atom '+i+'))')
    .reduce((a,b)=>'(.both '+a+' '+b+')');
  const ops=[],pila=[];
  for(const [op,k] of programa){
    if(op==='atom'){
      const i=positions.indexOf(k);
      if(i<0)revisarError();
      pila.push(valores[i]);
      ops.push('.read '+i);
    }else if(op==='not'&&pila.length){
      const a=pila.pop();
      pila.push(a===null?null:!a);
      ops.push('.flip');
    }else if(op==='and'&&pila.length>1){
      const b=pila.pop(),a=pila.pop();
      pila.push(a===false||b===false?false:a===true&&b===true?true:null);
      ops.push('.conj');
    }else revisarError();
  }
  if(pila.length!==1||pila[0]!==directo)revisarError();
  const env='(fun i : Nat => '+valores.map((v,i)=>'if i == '+i+' then '+valor(v)+' else ').join('')+'Tri.unknown)';
  const valorLean=valor(directo);
  const maquina='machine '+env+' '+expr;
  const controles='fun gate : Gate => match gate with\n'+Object.values(CONTROLES)
    .map(c=>'| .'+c+' => .unknown').join('\n');
  const goals=[
    'example : '+maquina+' = some '+valorLean+' := by decide',
    'example : execute '+env+' ['+ops.join(', ')+'] [] = some ['+valorLean+'] := by decide',
    'example : ¬ eligible ('+controles+') ('+maquina+') := by\n'+
      '  exact missingGate '+expr+' '+env+' ('+controles+') .binaryIdentity (by decide)',
  ].join('\n');
  return {calculo:{positions,trace,model_result:etiqueta(directo),goals},expr,prog:'['+ops.join(', ')+']'};
}

export function evaluar(perfil,facts){
  return proyectar(preparar(perfil,facts)).calculo;
}

// Cada dato de la instancia procede de una enumeración cerrada o de una
// coordenada cotejada. El nombre de la premisa forma parte del registro.
function sellarRegistro(r,expr,prog){
  const d=r.request.documento;
  function fijo(t){
    if(typeof t!=='string'||!/^[0-9A-Za-z_.]{1,96}$/.test(t))revisarError();
    return '"'+t+'"';
  }
  const origen=[fijo(d.sha256),d.pagina,fijo(d.id),fijo(r.source.source_id),fijo(r.edition.edition_id),
    fijo(r.locator.article),r.locator.page,fijo(r.locator.passage_sha256),fijo(r.revision_id),
    fijo(r.input_sha256),fijo(r.compile_run_id),fijo(r.review_id)];
  const entrada=r.positions.map(n=>{
    const datos=r.request.facts;
    const v=!Object.hasOwn(datos,n)?'omitido':datos[n]===null?'dudoso':datos[n]?'si':'no';
    return '('+fijo(n)+', .'+v+')';
  });
  const celdas=r.positions.map(n=>{
    const t=r.trace.find(x=>x.premise_id===n);
    return '('+fijo(n)+', '+(t.state!=='absent')+', '+valor(t.assumed)+')';
  });
  // Usar las estructuras producidas en la misma evaluación, sin releer archivos.
  if(!expr||!prog||!/^[.()a-z 0-9]+$/.test(expr)||!/^\[[.a-z, 0-9]+\]$/.test(prog))revisarError();
  const v={supported:'Tri.yes',blocked:'Tri.no',open:'Tri.unknown'}[r.model_result];
  return [
    'open Lexlean.Registro',
    'def coordenadas : Origen := ⟨'+origen.join(', ')+'⟩',
    'def declaracion : Declaracion := ⟨coordenadas, ['+entrada.join(', ')+']⟩',
    'def evidencia : Acta := ⟨coordenadas, ['+celdas.join(', ')+']⟩',
    'example : registrar declaracion = evidencia ∧ reabrir evidencia = some declaracion := by',
    '  exact ⟨rfl, rfl⟩',
    'example : emit '+expr+' [] = '+prog+' ∧',
    '    machine (entorno evidencia) '+expr+' = some '+v+' ∧',
    '    execute (entorno evidencia) '+prog+' [] = some ['+v+'] := by',
    '  exact ⟨rfl, rfl, rfl⟩',
  ].join('\n');
}

export async function revisar(entrada){
  objeto(entrada,['documento','fragment','facts']);
  const {documento,fragment,facts}=entrada;
  objeto(documento,['sha256','pagina','id']);
  objeto(fragment,['norma','localizador','texto']);
  if(Object.values(fragment).some(v=>typeof v!=='string'))revisarError();
  const perfil=fragment.localizador;
  const {calculo,expr,prog}=proyectar(preparar(perfil,facts));
  const {sha256,pagina,id}=documento;
  const [tramo,input]=PASAJE[perfil];
  const original=sha256===PDF && id===tramo && pagina===CATALOGO[perfil].locator.page;
  const extracto=sha256===EXTRACTO && id==='S2' && pagina===1 && perfil==='69.10';
  if(!original&&!extracto)revisarError();
  const request=structuredClone(entrada);
  const r=await compilar(request.fragment);
  if(r.status!=='candidate'||r.input_sha256!==input || r.admitted!==false||
    r.binding!==false||r.proof_ref!==null||r.revision_id!==CATALOGO[perfil].revision_id)revisarError();
  const gates=Object.fromEntries(Object.keys(CONTROLES).map(k=>[k,'unknown']));
  const review_id=await digest([r.compile_run_id,calculo.trace]);
  const goals_sha256=await sello(calculo.goals);
  const informe={schema:'lexleanrd.revision-documental/1',request,compiler:r.compiler,
    build_sha256:r.build_sha256,input_sha256:r.input_sha256,source:r.source,edition:r.edition,
    locator:r.locator,rule_id:r.rule_id,revision_id:r.revision_id,compile_run_id:r.compile_run_id,
    review_id, ...calculo,goals_sha256,base_sha256:BASE,lean_status:'goal_only',
    gates,decision:'abstain',binding:false,admitted:false,proof_ref:null};
  informe.registro_sha256=REGISTRO;
  informe.resguardo=sellarRegistro(informe,expr,prog);
  informe.resguardo_sha256=await sello(informe.resguardo);
  return {...informe,origin_id:await digest(informe)};
}

export async function construirLean(informe,base,registro){
  const copia=canon(informe);
  const r=await revisar(informe.request);
  if(canon(r)!==copia||typeof base!=='string'||await sello(base)!==BASE)revisarError();
  if(typeof registro!=='string'||await sello(registro)!==REGISTRO||
    !registro.startsWith('import ReviewIR\n'))revisarError();
  // El comentario enlaza el recibo. Por sí solo no prueba la procedencia.
  return base+'\n'+registro.slice('import ReviewIR\n'.length)+'\nopen Lexlean.ReviewIR\n'+
    '-- lexleanrd.revision-documental/1 '+r.origin_id+'\n'+r.goals+'\n'+r.resguardo+'\n';
}

// Una operación aporta o rectifica un valor, nunca borra una respuesta.
// La revisión de una premisa conocida se distingue del aporte de un dato.
export function cambiosMinimos(perfil,facts,meta){
  if(!['supported','blocked'].includes(meta))revisarError();
  const {positions}=preparar(perfil,facts);
  // El catálogo acotado usa como máximo tres posiciones. Ningún perfil nuevo se
  // permite aquí sin revisar el coste de enumerar las alternativas.
  if(positions.length>3)revisarError();
  const candidatas=[];
  function visitar(i,d,ruta){
    if(i===positions.length){
      if(evaluar(perfil,d).model_result===meta)candidatas.push(ruta);
      return;
    }
    const premise_id=positions[i];
    visitar(i+1,d,ruta);
    for(const valor of [false,true]){
      if(d[premise_id]===valor)continue;
      const rectifica=typeof d[premise_id]==='boolean';
      visitar(i+1,{...d,[premise_id]:valor},[...ruta,{premise_id,valor,rectifica}]);
    }
  }
  visitar(0,{...facts},[]);
  const coste=xs=>xs.length?Math.min(...xs.map(x=>x.length)):null;
  const minimo=coste(candidatas);
  const completando=coste(candidatas.filter(x=>x.every(c=>!c.rectifica)));
  return {minimo,completando,alternativas:candidatas.filter(x=>x.length===minimo)};
}
