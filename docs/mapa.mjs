/** Mapa trazable y búsqueda finita de cambios hipotéticos de hechos acreditados. */
import { evaluarCaso, normalizarActo, prepararHipotesis } from './casos.mjs';

const id = (tipo, valor) => `${tipo}:${valor}`;
const idActo = (acto) => id('acto',normalizarActo(acto));
const nodo = (tipo, clave, estado, activo, explicacion, otros={}) =>
  ({id:id(tipo,clave),tipo,estado,activo,explicacion,...otros});
const arista = (desde,hasta,tipo,activo,explicacion) => ({desde,hasta,tipo,activo,explicacion});
const texto = (v) => typeof v==='string' && !!v.trim();
const salidaActo = (resultado,acto) => [...new Set(resultado.consecuencias
  .filter(c=>normalizarActo(c.acto)===normalizarActo(acto)).map(c=>c.efecto))].sort();

/** Las aristas describen activación local, oposición y prioridad; no son certificados. */
export function mapaActivacion(caso) {
  const evaluacion=evaluarCaso(caso);
  const base={estado:evaluacion.estado,vinculante:false,ejecutable:false,diagnosticos:evaluacion.diagnosticos,evaluacion};
  if(evaluacion.estado==='invalido') return {...base,nodos:[],aristas:[]};
  const nodos=[], aristas=[];
  const hechos=new Map(evaluacion.hechos.map(h=>[h.id,h]));
  const reglas=new Map(evaluacion.reglas.map(r=>[r.id,r]));
  const pruebas=new Map(evaluacion.hechos.flatMap(h=>h.detallePruebas.map(p=>[p.id,p])));
  for(const parte of caso.partes){
    nodos.push(nodo('parte',parte,'declarada',true,'Parte declarada en el marco sintético.',{referencia:parte}));
  }
  for(const p of caso.pruebas){
    const detalle=pruebas.get(p.id), activa=detalle.estado==='utilizable';
    const explicacion=activa?'Cumple los requisitos probatorios declarados.':
      detalle.estado==='excluida'?'Admisión expresamente excluida.':`Pendiente: ${detalle.faltantes.join(', ')}.`;
    nodos.push(nodo('prueba',p.id,detalle.estado,activa,explicacion,{referencia:p.id,parte:p.parte,
      documento:p.documento,sha256:p.sha256,pagina:p.pagina,medio:p.medio,fundamento:p.regla,signo:p.signo}));
    aristas.push(arista(id('parte',p.parte),id('prueba',p.id),'presenta',true,'Presentación declarada, con independencia de la admisión.'));
    aristas.push(arista(id('prueba',p.id),id('hecho',p.hecho),p.signo||'signo_pendiente',activa,explicacion));
  }
  for(const h of caso.hechos){
    const resultado=hechos.get(h.id);
    nodos.push(nodo('hecho',h.id,resultado.estado,['probado','refutado'].includes(resultado.estado),
      resultado.explicacion,{referencia:h.id,descripcion:h.descripcion,valoracion:h.valoracion,
        estandar:h.estandar,motivo:h.motivo,pruebas:resultado.pruebas.slice()}));
  }
  const actos=new Map();
  for(const r of caso.reglas){
    const resultado=reglas.get(r.id), activa=resultado.estado==='aplicable_condicional';
    const fuenteRevisada=r.revisada===true && texto(r.fuente);
    nodos.push(nodo('fuente',r.id,fuenteRevisada?'revisada_declarada':'pendiente',Boolean(fuenteRevisada),
      fuenteRevisada?'Fuente y revisión declaradas por quien configura el caso.':'Falta fuente o revisión expresa.',{referencia:r.id,fuente:r.fuente}));
    nodos.push(nodo('regla',r.id,resultado.estado,activa,resultado.explicacion,{referencia:r.id,fuente:r.fuente,
      rango:r.rango,requiere:r.requiere.slice(),excepciones:r.excepciones.slice(),superiores:r.superiores.slice(),efecto:r.efecto,acto:r.acto,
      desplazadaPor:resultado.desplazadaPor??null}));
    aristas.push(arista(id('fuente',r.id),id('regla',r.id),'fundamenta',Boolean(fuenteRevisada),'Revisión de fuente declarada; no acredita por sí sola aplicabilidad.'));
    for(const requisito of r.requiere){
      const h=hechos.get(requisito);
      aristas.push(arista(id('hecho',requisito),id('regla',r.id),'requiere',h.estado==='probado',
        `Requisito ${requisito}: ${h.estado}.`));
    }
    for(const excepcion of r.excepciones){
      const h=hechos.get(excepcion);
      const motivos={probado:'Excepción activa; bloquea la regla.',refutado:'Excepción declarada refutada; no bloquea esta regla.'};
      aristas.push(arista(id('hecho',excepcion),id('regla',r.id),'excepcion',h.estado==='probado',
        motivos[h.estado]??`Excepción en estado ${h.estado}; pendiente de resolución expresa.`));
    }
    for(const superior of r.superiores){
      const s=reglas.get(superior), aplicada=resultado.desplazadaPor===superior && s.estado==='aplicable_condicional';
      aristas.push(arista(id('regla',superior),id('regla',r.id),'superior',aplicada,
        aplicada?'Prioridad expresa ejercida frente al efecto opuesto.':`Vínculo declarado; superior ${s.estado}, subordinada ${resultado.estado}.`));
    }
    if(resultado.desplazadaPor&&!r.superiores.includes(resultado.desplazadaPor)){
      const s=reglas.get(resultado.desplazadaPor);
      aristas.push(arista(id('regla',s.id),id('regla',r.id),'superior_transitivo',s.estado==='aplicable_condicional',
        `Prioridad derivada de la cadena expresa; superior ${s.estado}.`));
    }
    const clave=normalizarActo(r.acto);
    if(!actos.has(clave)) actos.set(clave,{acto:r.acto,reglas:[]});
    actos.get(clave).reglas.push(r.id);
    aristas.push(arista(id('regla',r.id),idActo(r.acto),'consecuencia',activa,
      activa?`Consecuencia condicional: ${r.efecto}.`:`Regla ${resultado.estado}; efecto sin afirmar.`));
  }
  for(const [clave,grupo] of actos){
    const salida=salidaActo(evaluacion,grupo.acto);
    const motivo=grupo.reglas.map(r=>`${r}: ${reglas.get(r).estado}`).join('; ');
    nodos.push(nodo('acto',clave,salida.length?'condicional':'sin_consecuencia',salida.length>0,
      `${salida.length?`Efectos condicionales: ${salida.join(', ')}.`:'Sin consecuencia condicional.'} ${motivo}.`,
      {referencia:grupo.acto,efectos:salida}));
  }
  for(const c of evaluacion.conflictos){
    aristas.push(arista(id('regla',c.reglas[0]),id('regla',c.reglas[1]),'oposicion',
      c.estado!=='resuelto_jerarquia',c.explicacion));
  }
  return {...base,nodos,aristas};
}

/** Genera una cardinalidad cada vez, con memoria lineal en el número de hipótesis. */
function* combinaciones(n,k){
  const indices=Array.from({length:k},(_,i)=>i);
  while(true){
    yield indices.slice();
    let pos=k-1;
    while(pos>=0&&indices[pos]===n-k+pos) pos--;
    if(pos<0) return;
    indices[pos]++;
    for(let i=pos+1;i<k;i++) indices[i]=indices[i-1]+1;
  }
}

export function contrafactualesMinimos(caso, opciones={}){
  const {acto,hipotesis,limiteEvaluaciones=4096}=opciones??{};
  const base={acto:typeof acto==='string'?acto:'',vinculante:false,ejecutable:false,
    salidaOriginal:[],minCambios:null,alternativas:[],evaluaciones:0,exhaustivo:false};
  if(!texto(acto)||!Number.isSafeInteger(limiteEvaluaciones)||limiteEvaluaciones<0){
    return {...base,estado:'invalido',diagnosticos:['Acto explícito y límite entero no negativo requeridos.']};
  }
  const preparado=prepararHipotesis(caso,hipotesis);
  if(preparado.diagnosticos.length) return {...base,estado:'invalido',diagnosticos:preparado.diagnosticos};
  if(!Array.isArray(caso.reglas)||!caso.reglas.some(r=>normalizarActo(r.acto)===normalizarActo(acto))){
    return {...base,estado:'invalido',diagnosticos:['Acto ausente del conjunto de reglas.']};
  }
  const original=salidaActo(preparado.original,acto);
  const contexto={...base,salidaOriginal:original};
  const n=preparado.hipotesis.length;
  let evaluaciones=0;
  for(let k=1;k<=n;k++){
    const alternativas=[];
    for(const indices of combinaciones(n,k)){
      if(evaluaciones===limiteEvaluaciones){
        return {...contexto,estado:'agotado',evaluaciones,minCambios:alternativas.length?k:null,alternativas,
          diagnosticos:[`Límite ${limiteEvaluaciones} alcanzado antes de completar la cardinalidad ${k}. Las alternativas observadas quedan provisionales.`]};
      }
      const resultado=preparado.evaluar(indices);
      evaluaciones++;
      const salida=salidaActo(resultado,acto);
      if(JSON.stringify(salida)!==JSON.stringify(original)){
        alternativas.push({cambios:indices.map(i=>({...preparado.hipotesis[i]})),salida,
          estadoEvaluacion:resultado.estado});
      }
    }
    if(alternativas.length){
      return {...contexto,estado:alternativas.length===1?'unico':'multiples',minCambios:k,alternativas,evaluaciones,
        exhaustivo:true,diagnosticos:[`Se agotaron las combinaciones de cardinalidad hasta ${k}; hipótesis sin efecto jurídico.`]};
    }
  }
  return {...contexto,estado:'no_posible',evaluaciones,exhaustivo:true,
    diagnosticos:['El conjunto de hipótesis declarado no cambia los efectos condicionales del acto.']};
}
