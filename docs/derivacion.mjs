/** Dos lecturas opuestas. Una conclusión formal depende siempre de las premisas declaradas. */
import {casoEjemplo,evaluarCaso,normalizarActo,prepararHipotesis} from './casos.mjs';
import {contrafactualesMinimos} from './mapa.mjs';
import {fechaISO} from './tiempo.mjs';
import {huella} from './fuente.mjs';

const PROTOCOLO='lexleanrd.derivacion/1';
const BASE='611e59666939d60cbbe571ae116df28465626d51f3bfd834b75372d73d16476b';
const CLAVE=['jurisdiccion','version','acto','sujeto','momento','proposicion'];
const REVISION=['identidad','competencia','vigencia','alcance','supuesto','prioridad'];
const SALIDAS=['afirmada','negada','sinDato','conflicto'];
export const lecturaSalida=Object.freeze({afirmada:'permiso',negada:'prohibición',sinDato:'sin efecto derivado',conflicto:'conflicto'});
const texto=s=>typeof s==='string'&&s.trim().length>0;
const exactas=(obj,ks)=>obj!==null&&typeof obj==='object'&&!Array.isArray(obj)&&
  Object.keys(obj).length===ks.length&&ks.every(k=>Object.hasOwn(obj,k));
const misma=(a,b)=>exactas(a,CLAVE)&&exactas(b,CLAVE)&&CLAVE.every(k=>texto(a[k])&&a[k]===b[k]);
const hash=s=>huella(new TextEncoder().encode(s));
const pares=(menor,mayor)=>menor.superiores.length===1&&menor.superiores[0]===mayor.id&&mayor.superiores.length===0;
class Limite extends Error {}
function exigir(ok,mensaje){ if(!ok)throw new Limite(mensaje); }

// Una única representación reproducible para JSON sin pérdidas.
function canonico(x,n=0) {
  exigir(n<=30,'La solicitud excede la profundidad admitida.');
  if(x===null||typeof x==='string'||typeof x==='boolean'||Number.isSafeInteger(x))return JSON.stringify(x);
  if(Array.isArray(x)){
    exigir(Object.keys(x).length===x.length,'Se requiere una lista JSON completa.');
    return '['+x.map(v=>canonico(v,n+1)).join(',')+']';
  }
  exigir(typeof x==='object'&&Object.getPrototypeOf(x)===Object.prototype,'La solicitud requiere datos JSON simples.');
  return '{'+Object.keys(x).sort().map(k=>JSON.stringify(k)+':'+canonico(x[k],n+1)).join(',')+'}';
}

export function solicitudEjemplo(){
  const caso=casoEjemplo(),fecha='2024-06-30',version='Ejemplo 1';
  const revisiones={};
  for(const r of caso.reglas){
    r.fechaAplicacion=fecha;
    revisiones[r.id]={fecha,version,origen:null,fundamento:'Premisas declaradas del ejercicio didáctico.',
      ...Object.fromEntries(REVISION.map(k=>[k,true]))};
  }
  const clave={jurisdiccion:'Taller sintético',version:'Marco común 1',acto:caso.reglas[0].acto,
    sujeto:'Parte A',momento:fecha,proposicion:'Se permite activar el envío hipotético.'};
  return {schema:PROTOCOLO,caso,revisiones,claves:{N_INF:{...clave},N_SUP:{...clave}},
    oposicionConfirmada:true,vinculo:{primera:'N_INF',segunda:'N_SUP',clave:{...clave},revisado:true,
    directa:'negada',inversa:'afirmada',fundamento:{documento:'Orden de prioridad del ejercicio',pagina:1,localizador:'Párrafo 1'}}};
}

function preparar(s){
  exigir(exactas(s,['schema','caso','revisiones','claves','oposicionConfirmada','vinculo'])&&s.schema===PROTOCOLO,
    'Formato ajeno al contrato de derivación.');
  const {caso,revisiones,claves,vinculo:v}=s;
  const inicial=evaluarCaso(caso);
  exigir(inicial.estado!=='invalido','El expediente contiene referencias, fechas o relaciones inválidas.');
  exigir(s.oposicionConfirmada===true,'Falta confirmar que las lecturas se oponen bajo la misma clave.');
  const k=Object.values(claves??{})[0];
  exigir(misma(k,k)&&fechaISO(k.momento),'Falta completar la clave de seis componentes o la fecha válida.');
  const acto=normalizarActo(k.acto);
  const reglas=caso.reglas.filter(r=>texto(r.acto)&&normalizarActo(r.acto)===acto);
  const a=reglas.find(r=>r.efecto==='permite'),b=reglas.find(r=>r.efecto==='prohibe');
  exigir(a&&b&&reglas.length===2&&exactas(claves,[a.id,b.id]),'Se requiere exactamente un permiso y una prohibición referidos al mismo acto.');
  for(const r of [a,b]){
    const f=Object.hasOwn(revisiones??{},r.id)?revisiones[r.id]:null;
    exigir(misma(k,claves[r.id]),'La jurisdicción, el marco, el acto, el sujeto, el momento o la proposición difieren.');
    exigir(f&&REVISION.every(i=>f[i]===true)&&r.revisada===true&&texto(f.version)&&texto(f.fundamento)&&texto(r.fuente),
      'Cada regla requiere su fuente, versión, fundamento y seis controles de revisión.');
    exigir(r.fechaAplicacion===k.momento&&f.fecha===k.momento,'Las reglas y sus revisiones deben cubrir la fecha declarada.');
    exigir(r.requiere.length>0,'La versión actual exige al menos un requisito por regla.');
  }
  if(a.superiores.length||b.superiores.length){
    exigir(pares(a,b)||pares(b,a),'La prioridad involucra una cadena que excede el par seleccionado.');
    exigir(exactas(v,['primera','segunda','clave','revisado','directa','inversa','fundamento'])&&v.revisado===true&&
      v.primera===a.id&&v.segunda===b.id&&misma(k,v.clave),'Falta el vínculo de prioridad revisado para estas dos reglas y esta clave.');
    const f=v.fundamento;
    exigir(exactas(f,['documento','pagina','localizador'])&&texto(f.documento)&&texto(f.localizador)&&
      Number.isSafeInteger(f.pagina)&&f.pagina>0&&f.pagina<=1000000,'Indica documento, página válida y pasaje que fundamentan la prioridad.');
    exigir(pares(a,b)?v.directa==='negada'&&v.inversa==='afirmada':v.directa==='afirmada'&&v.inversa==='negada',
      'Examina los dos sentidos de prioridad. Deben coincidir con la relación declarada.');
  }else exigir(v===null,'No consta esa preferencia en el expediente.');
  const ids=[...new Set(reglas.flatMap(r=>[...r.requiere,...r.excepciones]))].sort();
  exigir(ids.length>=1&&ids.length<=4,'El modelo admite entre uno y cuatro hechos distintos por par.');
  const hechos=ids.map(id=>({id,estado:inicial.hechos.find(h=>h.id===id)?.estado}));
  exigir(hechos.every(h=>['probado','refutado'].includes(h.estado)),
    'Hay requisitos o excepciones sin valoración determinada y sustentada.');
  return {a,b,acto,hechos,v};
}

function clasificar(ev,acto){
  const pertenece=c=>normalizarActo(c.acto)===acto;
  const efectos=ev.consecuencias.filter(pertenece);
  exigir(efectos.length<=1&&!ev.conflictos.some(c=>pertenece(c)&&c.estado==='potencial'),
    'Una oposición pendiente impide expresar este par en el modelo.');
  if(efectos.length)return efectos[0].efecto==='permite'?'afirmada':'negada';
  return ev.conflictos.some(c=>pertenece(c)&&c.estado==='sin_resolver')?'conflicto':'sinDato';
}

function menores(filas){
  const minimo=filas.length?Math.min(...filas.map(f=>f.cambios.length)):null;
  return {minimo,alternativas:filas.filter(f=>f.cambios.length===minimo)};
}

function escenarios(caso,{acto,hechos,a,b}){
  const hipotesis=hechos.map(h=>({hecho:h.id,valor:h.estado==='probado'?'refutado':'probado',
    motivo:'Inversión hipotética de una valoración declarada. No modifica el expediente.'}));
  const motor=prepararHipotesis(caso,hipotesis);
  exigir(!motor.diagnosticos.length,'No se pudieron construir las hipótesis del par.');
  const tabla=Array.from({length:2**hechos.length},(_,mascara)=>{
    const indices=hechos.map((h,i)=>i).filter(i=>mascara&(1<<i));
    const ev=mascara?motor.evaluar(indices):motor.original;
    const reglas=[a,b].map(r=>{
      const {estado,explicacion}=ev.reglas.find(x=>x.id===r.id);
      return {id:r.id,estado,explicacion};
    });
    const valoraciones=hechos.map(({id})=>({id,estado:ev.hechos.find(h=>h.id===id).estado}));
    return {mascara,cambios:indices.map(i=>hechos[i].id),resultado:clasificar(ev,acto),reglas,valoraciones};
  });
  const resultado=tabla[0].resultado;
  // Conflicto y ausencia de efecto reciben diagnósticos distintos. Ambos suspenden la salida.
  const efecto=x=>['afirmada','negada'].includes(x)?x:null;
  const dif=menores(tabla.filter(f=>efecto(f.resultado)!==efecto(resultado)));
  const previo=contrafactualesMinimos(caso,{acto,hipotesis});
  const conjuntos=xs=>JSON.stringify(xs.map(x=>JSON.stringify(x)).sort());
  exigir(previo.exhaustivo&&previo.minCambios===dif.minimo&&
    conjuntos(previo.alternativas.map(f=>f.cambios.map(c=>c.hecho)))===conjuntos(dif.alternativas.map(f=>f.cambios)),
    'El mínimo no coincide con el calculado por el mapa.');
  const objetivos=Object.fromEntries(SALIDAS.map(x=>[x,menores(tabla.filter(f=>f.resultado===x))]));
  return {resultado,tabla,...dif,objetivos};
}

// El generador solo interpola posiciones, operadores, estados cerrados, una página natural y la huella.
// Los símbolos anónimos preservan las igualdades de una sola clave y los dos identificadores distintos.
function emitir({a,b,v,hechos},{tabla,resultado,minimo,alternativas,objetivos},digest){
  const vars=hechos.map((_,i)=>'b'+(i+1));
  const nombres=vars.join(' '),args='('+nombres+' : Bool)';
  const patron=m=>vars.map((_,i)=>Boolean(m&(1<<i))).join(' ');
  const ini=patron(0);
  const recorrer=vars.map(v=>'cases '+v).join(' <;> ')+' <;> decide';
  const conjunto=filas=>filas.map(f=>'('+vars.map((v,i)=>v+' = '+Boolean(f.mascara&(1<<i))).join(' ∧ ')+')').join(' ∨ ');
  const indices=new Map(hechos.map((h,i)=>[h.id,'h'+(i+1)]));
  const condicion=(ids,op)=>'(valorar ('+(ids.map(id=>indices.get(id)).join(op)||'false')+'))';
  const regla=(r,num)=>'  let r'+num+' : Regla := ⟨"R'+num+'", clave, '+(num===1)+',\n'+
    '    ⟨.afirmada, .afirmada, .afirmada, '+condicion(r.requiere,' && ')+', '+condicion(r.excepciones,' || ')+'⟩⟩';
  function consulta(i,m,hoja){
    if(i===vars.length)return hoja(tabla[m]);
    return '(if '+vars[i]+' then '+consulta(i+1,m|(1<<i),hoja)+' else '+consulta(i+1,m,hoja)+')';
  }
  const habilitadas=f=>'('+f.reglas.map(x=>['aplicable_condicional','desplazada','conflicto'].includes(x.estado)).join(', ')+')';
  const sentido=a.superiores.length?'segunda':b.superiores.length?'primera':'ninguna';
  const fijos=Object.values(objetivos).flatMap(x=>x.alternativas);
  const referencia=v?'⟨"D", '+v.fundamento.pagina+', "L"⟩, objetivo, .'+v.directa+', .'+v.inversa:
    '⟨"", 0, ""⟩, objetivo, .sinDato, .sinDato';
  const filas=[
    '', '/- Huella SHA-256 de la solicitud canónica: '+digest,
    '   R1 permite, R2 prohíbe. Cada bit verdadero invierte una valoración.',
    '   Jurisdicción, marco común, acto, sujeto, momento y proposición se sustituyen por símbolos.',
    '   El examen de fuentes, revisiones y hechos queda fuera de la demostración. -/',
    'namespace LexLean.Instancia',
    'open LexLean.Nucleo LexLean.Activacion',
    'set_option maxHeartbeats 4000000',
    'set_option maxRecDepth 3000','',
    'def clave : Clave := ⟨"J", "V", "A", "S", "M", "P"⟩',
    'def vinculo : Vinculo := ⟨"R1", "R2", clave, '+referencia+'⟩',
    'def valorar (x : Bool) : Estado := if x then .afirmada else .negada','',
    'def reglasDelCaso '+args+' : Regla × Regla :=',
    ...hechos.map((h,i)=>'  let h'+(i+1)+' : Bool := '+(h.estado==='probado'?'!':'')+vars[i]),
    regla(a,1),regla(b,2),'  (r1,r2)','',
    'def activas '+args+' : Bool × Bool :=',
    '  let par := reglasDelCaso '+nombres,
    '  (decide (activar par.fst.condiciones = .activa), decide (activar par.snd.condiciones = .activa))','',
    'def prioridad '+args+' : Prioridad :=',
    '  let par := reglasDelCaso '+nombres,
    '  preferencia par.fst par.snd vinculo','',
    'def resultado '+args+' : Option Estado :=',
    '  let par := reglasDelCaso '+nombres,
    '  confrontar par.fst par.snd vinculo','',
    'def costo '+args+' : Nat := '+vars.map(v=>'(if '+v+' then 1 else 0)').join(' + '),
    'def efecto : Option Estado → Nat',
    '  | some .afirmada => 1','  | some .negada => 2','  | _ => 0','',
    '-- Tabla calculada por el evaluador de expedientes.',
    'def esperadas '+args+' : Bool × Bool :=','  '+consulta(0,0,habilitadas),'',
    'def esperado '+args+' : Option Estado :=','  '+consulta(0,0,f=>'some .'+f.resultado),'',
    'def minimoPorEstado : Estado → Option Nat',
    ...SALIDAS.map(x=>'  | .'+x+' => '+(objetivos[x].minimo===null?'none':'some '+objetivos[x].minimo)),'',
    'def alcanzaCota : Option Nat → Nat → Bool',
    '  | some k, n => decide (k ≤ n)','  | none, _ => false','',
  ];
  const nombresTeoremas=[];
  function agregar(id,binders,tesis,prueba){
    nombresTeoremas.push(id);
    filas.push('theorem '+id+binders+' :','    '+tesis+' := by','  '+prueba,'');
  }
  const comparacion='resultado '+nombres;
  const costo='costo '+nombres;
  agregar('resultadoInicial','','resultado '+ini+' = some .'+resultado,'decide');
  agregar('tablaActivacion',' '+args,'activas '+nombres+' = esperadas '+nombres,recorrer);
  agregar('prioridadDelPar',' '+args,'prioridad '+nombres+' = .'+sentido,recorrer);
  agregar('tablaCompleta',' '+args,comparacion+' = esperado '+nombres,recorrer);
  const reescribir='rw [tablaCompleta]\n  '+recorrer;
  const cambia='efecto ('+comparacion+') ≠ efecto (some .'+resultado+')';
  if(minimo===null){
    agregar('ningunCambio',' '+args,'efecto ('+comparacion+') = efecto (some .'+resultado+')',reescribir);
  }else{
    agregar('cota',' '+args,cambia+' → '+minimo+' ≤ '+costo,reescribir);
    agregar('todosLosMinimos',' '+args,'('+cambia+' ∧ '+costo+' ≤ '+minimo+') ↔\n    ('+conjunto(alternativas)+')',reescribir);
    const testigo=patron(alternativas[0].mascara);
    agregar('testigo','','efecto (resultado '+testigo+') ≠ efecto (some .'+resultado+') ∧ costo '+testigo+' = '+minimo,
      'rw [tablaCompleta]\n  decide');
  }
  const e='(('+comparacion+').getD .sinDato)';
  agregar('cotaPorObjetivo',' '+args,'alcanzaCota (minimoPorEstado '+e+') ('+costo+') = true',reescribir);
  agregar('fronteraExacta',' '+args,'(minimoPorEstado '+e+' = some ('+costo+')) ↔\n    ('+conjunto(fijos)+')',reescribir);
  agregar('objetivosImposibles',' (e : Estado)','minimoPorEstado e = none ↔\n    ('+
    tabla.map(f=>'resultado '+patron(f.mascara)+' ≠ some e').join(' ∧\n     ')+')',
    'simp only [tablaCompleta]\n  cases e <;> decide');
  for(const x of SALIDAS){
    const fila=objetivos[x].alternativas[0];
    if(!fila)continue;
    const p=patron(fila.mascara);
    agregar('alcanza_'+x,'','resultado '+p+' = some .'+x+' ∧ minimoPorEstado .'+x+' = some (costo '+p+')',
      'rw [tablaCompleta]\n  decide');
  }
  filas.push(...nombresTeoremas.map(x=>'#print axioms '+x),'','end LexLean.Instancia','');
  return filas.join('\n');
}

function explicar({a,b,v,hechos},r){
  const requisitos=regla=>'requiere '+regla.requiere.join(' y ')+
    (regla.excepciones.length?' y deja de aplicarse si se acredita alguna excepción ('+regla.excepciones.join(', ')+')':'');
  const preferencia=v?'Si ambas se activan, el vínculo declarado da prioridad a '+(v.directa==='afirmada'?a.id:b.id)+'.':
    'Si ambas se activan, se conserva el conflicto porque falta una prioridad demostrada.';
  const cambios=r.alternativas.map(f=>'Al invertir '+f.cambios.join(' y ')+', el resultado es «'+lecturaSalida[f.resultado]+'».');
  return ['Bajo las valoraciones declaradas, el resultado para «'+a.acto+'» es «'+lecturaSalida[r.resultado]+'».',
    'R1 ('+a.id+') permite el acto, '+requisitos(a)+'.','R2 ('+b.id+') prohíbe el acto, '+requisitos(b)+'.',
    preferencia,...hechos.map((h,i)=>'b'+(i+1)+' invierte '+h.id+' ('+h.estado+').'),
    r.minimo===null?'Ninguna combinación cambia el efecto derivado.':'El número mínimo de cambios de valoración es '+r.minimo+'.',
    ...cambios,'Se examinaron '+r.tabla.length+' combinaciones. El análisis mantiene fijas las reglas y su prioridad. '+
    'Los cambios son hipótesis y no alteran las pruebas.'].join(' ');
}

export async function compilarDerivacion(entrada,base){
  const flags={verificada:false,vinculante:false,ejecutable:false};
  try{
    const s=structuredClone(entrada);
    const json=canonico(s);
    exigir(json.length<=2000000,'La solicitud supera el límite local de dos millones de caracteres.');
    exigir(typeof base==='string'&&await hash(base)===BASE,'La base Lean falta o no coincide con la edición revisada.');
    const par=preparar(s);
    const r=escenarios(s.caso,par);
    const digest=await hash(json);
    return {estado:'preparada',...flags,entrada:s,hechos:par.hechos,...r,huella:digest,
      prosa:explicar(par,r),lean:base+emitir(par,r,digest)};
  }catch(error){
    return {estado:'abstencion',...flags,lean:null,razon:error instanceof Limite?error.message:
      'No se pudo validar la solicitud o calcular su huella local. Revisa los datos y el navegador.'};
  }
}
