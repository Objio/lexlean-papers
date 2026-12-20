/** Laboratorio didáctico: cotejo de supuestos y consecuencias condicionales. */
import {fechaISO} from './tiempo.mjs';

const SIGNOS = new Set(['apoya', 'refuta']);
const ADMISIONES = new Set(['pendiente', 'admitida', 'excluida']);
const VALORACIONES = new Set(['pendiente', 'probado', 'refutado', 'controvertido']);
const EFECTOS = new Set(['permite', 'prohibe', 'obliga']);
const texto = (v) => typeof v === 'string' && v.trim().length > 0;
const objeto = (v) => v !== null && typeof v === 'object' && !Array.isArray(v);
const identidad = (v) => texto(v) && v === v.trim() && !/[\x00-\x1f\x7f]/.test(v);
const vacio = (v) => v === undefined || v === null || (typeof v === 'string' && !texto(v));

function indexar(lista, nombre, diagnosticos) {
  const indice = new Map();
  if (!Array.isArray(lista)) {
    diagnosticos.push(`${nombre}: se requiere una lista explícita.`);
    return indice;
  }
  for (const fila of lista) {
    if (!objeto(fila) || !identidad(fila.id)) {
      diagnosticos.push(`${nombre}: identificador ausente o inválido.`);
    } else if (indice.has(fila.id)) {
      diagnosticos.push(`${nombre}: identificador duplicado ${fila.id}.`);
    } else {
      indice.set(fila.id, fila);
    }
  }
  return indice;
}

function revisarReferencias(regla, campo, indice, diagnosticos) {
  const refs = regla[campo];
  if (!Array.isArray(refs)) {
    diagnosticos.push(`${regla.id}: ${campo} requiere lista explícita, incluso si está vacía.`);
    return;
  }
  const vistos = new Set();
  for (const id of refs) {
    if (!identidad(id) || !indice.has(id)) {
      diagnosticos.push(`${regla.id}: referencia ${campo} ausente o inválida ${typeof id === 'string' ? id : ''}.`);
    } else if (vistos.has(id)) {
      diagnosticos.push(`${regla.id}: referencia duplicada en ${campo}: ${id}.`);
    }
    vistos.add(id);
  }
}

function validar(caso) {
  const diagnosticos = [];
  if (!objeto(caso)) return { diagnosticos: ['Se requiere un caso con marco, partes, pruebas, hechos y reglas.'] };
  if (!texto(caso.marco)) diagnosticos.push('Marco de evaluación ausente.');
  const partes = new Set();
  if (!Array.isArray(caso.partes) || caso.partes.length === 0) {
    diagnosticos.push('Se requiere una lista no vacía de partes.');
  } else {
    for (const parte of caso.partes) {
      if (!identidad(parte)) diagnosticos.push('Identificador de parte ausente o inválido.');
      else if (partes.has(parte)) diagnosticos.push(`Parte duplicada: ${parte}.`);
      partes.add(parte);
    }
  }
  const pruebas = indexar(caso.pruebas, 'Pruebas', diagnosticos);
  const hechos = indexar(caso.hechos, 'Hechos', diagnosticos);
  const reglas = indexar(caso.reglas, 'Reglas', diagnosticos);
  for (const p of pruebas.values()) {
    if (!partes.has(p.parte)) diagnosticos.push(`${p.id}: parte ausente o no declarada.`);
    if (!hechos.has(p.hecho)) diagnosticos.push(`${p.id}: hecho ausente o no declarado.`);
    if (!vacio(p.signo) && !SIGNOS.has(p.signo)) diagnosticos.push(`${p.id}: signo inválido.`);
    if (!vacio(p.admision) && !ADMISIONES.has(p.admision)) diagnosticos.push(`${p.id}: admisión inválida.`);
    for (const k of ['autentica','contradiccion']) {
      if (!vacio(p[k]) && typeof p[k] !== 'boolean') diagnosticos.push(`${p.id}: ${k} requiere booleano explícito.`);
    }
  }
  for (const h of hechos.values()) {
    if (!vacio(h.valoracion) && !VALORACIONES.has(h.valoracion)) diagnosticos.push(`${h.id}: valoración inválida.`);
  }
  const fechas = new Map();
  for (const r of reglas.values()) {
    if (!Number.isSafeInteger(r.rango) || r.rango < 1) diagnosticos.push(`${r.id}: rango debe ser entero positivo.`);
    if (!EFECTOS.has(r.efecto)) diagnosticos.push(`${r.id}: efecto ausente o inválido.`);
    if (!texto(r.acto)) diagnosticos.push(`${r.id}: acto ausente, imposible cotejar oposición.`);
    if (!vacio(r.revisada) && typeof r.revisada !== 'boolean') diagnosticos.push(`${r.id}: revisión requiere booleano explícito.`);
    if (Object.hasOwn(r,'fechaAplicacion') && !fechaISO(r.fechaAplicacion))
      diagnosticos.push(`${r.id}: fecha de aplicación inválida.`);
    // La fecha es común para el mismo sujeto y acto dentro de este expediente.
    // Los perfiles sin fecha son solo ensayos abstractos, separados de los fechados.
    if (texto(r.acto) && r.revisada === true) {
      const clave=normalizarActo(r.acto);
      const previa=fechas.get(clave);
      if(previa && previa.fechaAplicacion!==r.fechaAplicacion)
        diagnosticos.push(`${r.id} y ${previa.id}: las fechas de aplicación del mismo acto no coinciden. Separe los escenarios.`);
      if(!previa)fechas.set(clave,r);
    }
    revisarReferencias(r, 'requiere', hechos, diagnosticos);
    revisarReferencias(r, 'excepciones', hechos, diagnosticos);
    revisarReferencias(r, 'superiores', reglas, diagnosticos);
    if(Array.isArray(r.requiere)&&Array.isArray(r.excepciones)){
      const excepciones=new Set(r.excepciones);
      for(const id of r.requiere)if(typeof id==='string'&&excepciones.has(id))
        diagnosticos.push(`${r.id}: ${id} figura como requisito y como excepción. Su activación exigiría afirmarlo y negarlo a la vez.`);
    }
    for (const id of Array.isArray(r.superiores) ? r.superiores : []) {
      const s = reglas.get(id);
      if(s && texto(r.acto) && texto(s.acto) && normalizarActo(r.acto)!==normalizarActo(s.acto))
        diagnosticos.push(`${r.id} y ${id}: el vínculo de prioridad exige el mismo acto y sujeto en todo el recorrido.`);
      if (s && !(s.rango < r.rango)) diagnosticos.push(`${r.id}: rango incompatible con superior ${id}.`);
    }
  }
  // Ordenación topológica explícita, independiente de la jerarquía numérica.
  const pendientes = new Map([...reglas.values()].map(r => [r.id, 0]));
  const inferiores = new Map([...reglas.keys()].map(id => [id, []]));
  for (const r of reglas.values()) {
    for (const id of Array.isArray(r.superiores) ? r.superiores : []) {
      if (reglas.has(id)) {
        pendientes.set(r.id, pendientes.get(r.id) + 1);
        inferiores.get(id).push(r.id);
      }
    }
  }
  const orden = [...pendientes].filter(([, n]) => n === 0).map(([id]) => id);
  for (let i = 0; i < orden.length; i++) {
    for (const id of inferiores.get(orden[i])) {
      pendientes.set(id, pendientes.get(id) - 1);
      if (pendientes.get(id) === 0) orden.push(id);
    }
  }
  if (orden.length !== reglas.size) diagnosticos.push(`Ciclo en jerarquía; impide ordenar: ${[...pendientes].filter(([,n])=>n>0).map(([id])=>id).join(', ')}.`);
  return { diagnosticos, pruebas, hechos, reglas, orden };
}

function detallePrueba(p) {
  if (p.admision === 'excluida') return { id:p.id, estado:'excluida', faltantes:[] };
  const faltantes = [];
  if (p.admision !== 'admitida') faltantes.push('admisión revisada');
  if (!texto(p.documento)) faltantes.push('documento');
  if (typeof p.sha256 !== 'string' || !/^[a-f0-9]{64}$/i.test(p.sha256)) faltantes.push('SHA-256');
  if (!Number.isSafeInteger(p.pagina) || p.pagina < 1) faltantes.push('página');
  if (!texto(p.medio)) faltantes.push('medio');
  if (!texto(p.regla)) faltantes.push('fundamento probatorio');
  if (!SIGNOS.has(p.signo)) faltantes.push('signo');
  if (p.autentica !== true) faltantes.push('autenticidad');
  if (p.contradiccion !== true) faltantes.push('contradicción');
  return { id:p.id, estado:faltantes.length ? 'pendiente' : 'utilizable', faltantes };
}

/** Una mención de identificador debe estar delimitada: E10 no acredita E1. */
function mencionaId(motivo, id, registrados) {
  const parteDeId = /[\p{L}\p{N}_.-]/u;
  for (let i = motivo.indexOf(id); i !== -1; i = motivo.indexOf(id, i+id.length)) {
    const antes = motivo[i-1] || '';
    const despues = motivo[i+id.length] || '';
    const puntoFinal=despues==='.' && /^(?:\s|$)/.test(motivo.slice(i+id.length+1)) &&
      !registrados.some(otro=>otro.startsWith(id+'.')&&motivo.startsWith(otro,i));
    if (!parteDeId.test(antes) && (puntoFinal || !parteDeId.test(despues))) return true;
  }
  return false;
}

function evaluarHecho(h, pruebas) {
  const detalles = pruebas.map(detallePrueba);
  const utilizables = new Set(detalles.filter(d=>d.estado==='utilizable').map(d=>d.id));
  const soportes = pruebas.filter(p=>utilizables.has(p.id)&&p.signo==='apoya').map(p=>p.id);
  const refutaciones = pruebas.filter(p=>utilizables.has(p.id)&&p.signo==='refuta').map(p=>p.id);
  const pendientes = detalles.filter(d=>d.estado==='pendiente');
  const excluidas = detalles.filter(d=>d.estado==='excluida').map(d=>d.id);
  const resumen = [
    `Apoyos admisibles: ${soportes.join(', ') || 'ninguno'}.`,
    `Refutaciones admisibles: ${refutaciones.join(', ') || 'ninguna'}.`,
    excluidas.length ? `Excluidas: ${excluidas.join(', ')}.` : '',
    ...pendientes.map(d=>`${d.id}: falta ${d.faltantes.join(', ')}.`),
  ].filter(Boolean).join(' ');
  const valoracion = VALORACIONES.has(h.valoracion) ? h.valoracion : 'pendiente';
  let estado = valoracion;
  let motivo;
  if (!texto(h.descripcion)) {
    estado='pendiente'; motivo='Falta descripción del hecho.';
  } else if (valoracion==='pendiente' || valoracion==='controvertido') {
    motivo=valoracion==='controvertido' ? 'La valoración declarada mantiene la controversia.' : 'Falta valoración expresa del juzgador.';
  } else if (!texto(h.estandar) || !texto(h.motivo)) {
    estado='pendiente'; motivo='Falta estándar o razón expresa del juzgador.';
  } else if (pendientes.length) {
    estado='pendiente'; motivo='Hay elementos de prueba pendientes de completar o excluir.';
  } else if (!(valoracion==='probado' ? soportes : refutaciones).length) {
    estado='pendiente'; motivo='La valoración declarada carece de un elemento admisible con el signo correspondiente.';
  } else {
    const favorables = valoracion==='probado' ? soportes : refutaciones;
    const contrarias = valoracion==='probado' ? refutaciones : soportes;
    const registrados = pruebas.map(p=>p.id);
    const noMencionadas = contrarias.filter(id=>!mencionaId(h.motivo,id,registrados));
    if (contrarias.length && (!favorables.some(id=>mencionaId(h.motivo,id,registrados)) || noMencionadas.length)) {
      estado='controvertido';
      motivo=`Razón declarada: ${h.motivo}. La controversia permanece: identificar al menos un elemento favorable (${favorables.join(', ')}) y cada elemento contrario (${contrarias.join(', ')}).`;
    } else {
      motivo=`Valoración declarada: ${valoracion}. Estándar: ${h.estandar}. Razón: ${h.motivo}.`;
    }
  }
  return { id:h.id, estado, pruebas:pruebas.map(p=>p.id), soportes, refutaciones,
    detallePruebas:detalles, explicacion:`${motivo} ${resumen}` };
}

function ancestrosDe(reglas, orden) {
  const ancestros = new Map();
  for (const id of orden) {
    const conjunto = new Set();
    for (const superior of reglas.get(id).superiores) {
      conjunto.add(superior);
      for (const previo of ancestros.get(superior)) conjunto.add(previo);
    }
    ancestros.set(id, conjunto);
  }
  return ancestros;
}

const revisada = (r) => r.revisada === true && texto(r.fuente) && texto(r.acto);

function evaluarRegla(r, hechos, reglas, ancestros) {
  const bases = {id:r.id, requiere:r.requiere.slice(), excepciones:r.excepciones.slice(), superiores:r.superiores.slice()};
  const salida = (estado, explicacion, jerarquiaVerificada = false) => ({...bases, estado, explicacion, jerarquiaVerificada});
  if (!revisada(r)) return salida('no_revisada', 'Falta revisión expresa, fuente o acto de la regla.');
  const sinRevision = [...ancestros.get(r.id)].filter(id=>!revisada(reglas.get(id)));
  if (sinRevision.length) return salida('pendiente', `Jerarquía pendiente de revisión: ${sinRevision.join(', ')}.`);
  const exigidos = r.requiere.map(id=>hechos.get(id));
  const excepciones = r.excepciones.map(id=>hechos.get(id));
  const refutados=exigidos.filter(h=>h.estado==='refutado').map(h=>h.id);
  const bloquean=excepciones.filter(h=>h.estado==='probado').map(h=>h.id);
  if (bloquean.length) return salida('exceptuada', `Excepción declarada probada: ${bloquean.join(', ')}.`, true);
  if (refutados.length) return salida('no_aplica', `Requisito declarado refutado: ${refutados.join(', ')}.`, true);
  const faltantes=exigidos.filter(h=>h.estado!=='probado').map(h=>h.id);
  const excepcionesPendientes=excepciones.filter(h=>h.estado!=='refutado').map(h=>h.id);
  if (faltantes.length || excepcionesPendientes.length) {
    return salida('pendiente', [
      faltantes.length ? `Requisitos por acreditar: ${faltantes.join(', ')}.` : '',
      excepcionesPendientes.length ? `Excepciones por resolver: ${excepcionesPendientes.join(', ')}.` : '',
    ].filter(Boolean).join(' '), true);
  }
  return salida('aplicable_condicional',
    `Requisitos declarados probados: ${r.requiere.join(', ') || 'ninguno'}. Excepciones declaradas refutadas: ${r.excepciones.join(', ') || 'ninguna'}. Fuente y jerarquía declaradas revisadas.`, true);
}

const opuestos = (a,b) => (a.efecto==='prohibe') !== (b.efecto==='prohibe');
const agregar = (r, estado, explicacion) => { r.estado=estado; r.explicacion += ` ${explicacion}`; };
export const normalizarActo = (acto) => acto.trim().replace(/\s+/g,' ').normalize('NFC').toLowerCase();

function resolverConflictos(reglas, evaluadas, ancestros) {
  const conflictos = [];
  const porActo=new Map();
  for (const r of reglas.values()) {
    if (!texto(r.acto)) continue;
    const clave=normalizarActo(r.acto);
    if (!porActo.has(clave)) porActo.set(clave,[]);
    porActo.get(clave).push(r);
  }
  for (const grupo of porActo.values()) {
    const acto=grupo[0].acto;
    const inicioConflictos=conflictos.length;
    const candidatas = grupo.filter(r=>evaluadas.get(r.id).estado==='aplicable_condicional');
    const indeterminadas = grupo.filter(r=>['pendiente','no_revisada'].includes(evaluadas.get(r.id).estado));
    // Las superiores de rango más alto se examinan antes. Una regla desplazada
    // deja de servir como fundamento para desplazar la siguiente.
    const vigentes = [];
    const desplazadas = new Map();
    for (const r of [...candidatas].sort((a,b)=>a.rango-b.rango)) {
      const superior = vigentes.find(s=>ancestros.get(r.id).has(s.id)&&opuestos(s,r));
      if (superior) {
        desplazadas.set(r.id,superior.id);
        evaluadas.get(r.id).desplazadaPor=superior.id;
        agregar(evaluadas.get(r.id),'desplazada',`Oposición con superior revisada ${superior.id}, inicialmente aplicable bajo los supuestos.`);
      } else vigentes.push(r);
    }
    for(let i=0;i<candidatas.length;i++){
      for(let j=i+1;j<candidatas.length;j++){
        const a=candidatas[i], b=candidatas[j];
        if(!opuestos(a,b)) continue;
        let estado, explicacion;
        if(desplazadas.has(a.id)||desplazadas.has(b.id)){
          estado='resuelto_jerarquia';
          explicacion=[a,b].filter(r=>desplazadas.has(r.id))
            .map(r=>`${r.id} queda desplazada por ${desplazadas.get(r.id)}.`).join(' ');
        }else{
          estado='sin_resolver';
          explicacion='Efectos opuestos sobre el mismo acto sin superior aplicable expresamente identificada.';
          agregar(evaluadas.get(a.id),'conflicto',`${b.id}: ${explicacion}`);
          agregar(evaluadas.get(b.id),'conflicto',`${a.id}: ${explicacion}`);
        }
        conflictos.push({reglas:[a.id,b.id],acto,estado,explicacion});
      }
    }
    for (const r of vigentes) {
      const resultado = evaluadas.get(r.id);
      if (resultado.estado!=='aplicable_condicional') continue;
      for (const otra of indeterminadas) {
        if (!opuestos(r,otra)) continue;
        // La prioridad solo opera entre dos reglas activas. Una oposición pendiente
        // suspende el resultado del acto aunque provenga de una regla inferior.
        const explicacion=`La posible oposición de ${otra.id} sigue pendiente de comprobación.`;
        agregar(resultado,'pendiente',explicacion);
        conflictos.push({reglas:[r.id,otra.id],acto,estado:'potencial',explicacion});
      }
    }
    // Si la superior queda a su vez en duda, el desplazamiento conserva la
    // abstención de la inferior: la oposición conjunta aún está abierta.
    for(const conflicto of conflictos.slice(inicioConflictos)){
      if (conflicto.estado!=='resuelto_jerarquia') continue;
      const superiorPendiente=conflicto.reglas.some(id=>desplazadas.has(id)&&
        evaluadas.get(desplazadas.get(id)).estado!=='aplicable_condicional');
      if (superiorPendiente) {
        conflicto.estado='potencial';
        conflicto.explicacion+=' La regla superior queda a su vez pendiente de resolución.';
      }
    }
  }
  return conflictos;
}

/** Devuelve únicamente correspondencias de los supuestos declarados. */
function prepararCaso(caso) {
  const validacion = validar(caso);
  if (validacion.diagnosticos.length) return {validacion};
  const porHecho = new Map([...validacion.hechos.keys()].map(id=>[id,[]]));
  for (const p of validacion.pruebas.values()) porHecho.get(p.hecho).push(p);
  const hechos = [...validacion.hechos.values()].map(h=>evaluarHecho(h,porHecho.get(h.id)));
  return {validacion,hechos,ancestros:ancestrosDe(validacion.reglas,validacion.orden)};
}

function resultadoInvalido(diagnosticos) {
  return { vinculante:false,ejecutable:false,estado:'invalido',hechos:[],reglas:[],conflictos:[],
    consecuencias:[],diagnosticos };
}

function resolverPreparado(preparado, hechos=preparado.hechos) {
  const {validacion,ancestros}=preparado;
  if (validacion.diagnosticos.length) return resultadoInvalido(validacion.diagnosticos);
  const base = {vinculante:false,ejecutable:false};
  const hechosPorId = new Map(hechos.map(h=>[h.id,h]));
  const reglas = [...validacion.reglas.values()].map(r=>evaluarRegla(r,hechosPorId,validacion.reglas,ancestros));
  const evaluadas=new Map(reglas.map(r=>[r.id,r]));
  const conflictos=resolverConflictos(validacion.reglas,evaluadas,ancestros);
  const consecuencias = reglas.filter(r=>r.estado==='aplicable_condicional')
    .map(r=>{const norma=validacion.reglas.get(r.id);return {regla:r.id,efecto:norma.efecto,acto:norma.acto};});
  const pendientes = [
    ...hechos.filter(h=>['pendiente','controvertido'].includes(h.estado)).map(h=>`${h.id}: ${h.explicacion}`),
    ...reglas.filter(r=>['pendiente','no_revisada','conflicto'].includes(r.estado)).map(r=>`${r.id}: ${r.explicacion}`),
  ];
  return { ...base, estado:pendientes.length ? consecuencias.length ? 'parcial' : 'abstencion' : 'condicional',
    hechos,reglas,conflictos,consecuencias,diagnosticos:pendientes };
}

/** Evaluación de las valoraciones y pruebas declaradas del caso. */
export function evaluarCaso(caso) {
  return resolverPreparado(prepararCaso(caso));
}

/**
 * Prepara una sola copia de las reglas y acreditaciones. La función interna
 * permite evaluar subconjuntos de hipótesis con las mismas reglas congeladas.
 * Los estados alternativos son supuestos, conservando la prueba original.
 */
export function prepararHipotesis(caso, hipotesis) {
  let copia;
  try {
    copia=structuredClone(caso);
  } catch {
    const diagnosticos=['El caso debe contener datos clonables.'];
    return {original:resultadoInvalido(diagnosticos),hipotesis:[],diagnosticos};
  }
  const preparado=prepararCaso(copia);
  const original=resolverPreparado(preparado);
  if (original.estado==='invalido') return {original,hipotesis:[],diagnosticos:original.diagnosticos.slice()};
  const diagnosticos=[];
  if (!Array.isArray(hipotesis)) return {original,hipotesis:[],diagnosticos:['Se requiere lista explícita de hipótesis.']};
  const hechosPorId=new Map(preparado.hechos.map(h=>[h.id,h]));
  const vistas=new Set();
  const normalizadas=[];
  for (const h of hipotesis) {
    if (!objeto(h) || Object.keys(h).length!==3 ||
      !['hecho','valor','motivo'].every(k=>Object.hasOwn(h,k))) {
      diagnosticos.push('Cada hipótesis admite exclusivamente hecho, valor y motivo.');
      continue;
    }
    const previo=hechosPorId.get(h.hecho);
    if (!previo || !['probado','refutado'].includes(previo.estado)) {
      diagnosticos.push(`Hipótesis ${typeof h.hecho==='string'?h.hecho:''}: requiere un hecho originalmente acreditado.`);
      continue;
    }
    const opuesto=previo.estado==='probado'?'refutado':'probado';
    if (h.valor!==opuesto || !texto(h.motivo)) {
      diagnosticos.push(`${h.hecho}: se exige el valor opuesto y un motivo hipotético explícito.`);
      continue;
    }
    if (vistas.has(h.hecho)) {
      diagnosticos.push(`${h.hecho}: hipótesis duplicada.`);
      continue;
    }
    vistas.add(h.hecho);
    normalizadas.push(Object.freeze({hecho:h.hecho,desde:previo.estado,valor:h.valor,motivo:h.motivo,hipotetico:true}));
  }
  if (diagnosticos.length) return {original,hipotesis:[],diagnosticos};
  for (const r of copia.reglas) {
    Object.freeze(r.requiere);Object.freeze(r.excepciones);Object.freeze(r.superiores);Object.freeze(r);
  }
  Object.freeze(copia.reglas);
  Object.freeze(normalizadas);
  function evaluar(indices) {
    if (!Array.isArray(indices) || new Set(indices).size!==indices.length ||
      indices.some(i=>!Number.isInteger(i)||i<0||i>=normalizadas.length)) {
      throw new RangeError('Subconjunto de hipótesis fuera de la lista validada.');
    }
    const cambios=indices.map(i=>normalizadas[i]);
    const porHecho=new Map(cambios.map(h=>[h.hecho,h]));
    const hechos=preparado.hechos.map(h=>{
      const cambio=porHecho.get(h.id);
      return cambio ? {...h,estado:cambio.valor,estadoOriginal:h.estado,hipotetico:true,
        explicacion:`Supuesto alternativo no acreditado: ${cambio.valor}. Motivo: ${cambio.motivo}. Valoración y evidencia originales: ${h.explicacion}`}
        : h;
    });
    return {...structuredClone(resolverPreparado(preparado,hechos)),hipotetico:true,
      cambiosHipoteticos:cambios.map(h=>({...h}))};
  }
  return {original:structuredClone(original),hipotesis:normalizadas,diagnosticos:[],evaluar};
}

const DOCUMENTOS = [
  ['D1 Aviso sintetico','365d68818b403d4bdf16726cde1c376ceaed70a02a57538f49881e4b0e449468'],
  ['D2 Objecion sintetica','eb6ebe68ddecf88e3b0c5b3a14313f9e081134e57024e072f9ed12bee0167f80'],
  ['D3 Confirmacion sintetica','606e483900c4196c21bcffe765677e093cb4df29393cad7e5dbdd183fb41010b'],
  ['D4 Excepcion sintetica','58b89be48f7f43a23590052bee97df5907a86215f859ab6519742d0bb80c4fec'],
  ['D5 Entrega sintetica','a17e240398954dac5cbda0bf7aed1e997317dc9e3d811233d25e08e233f2c8cd'],
];

export function casoEjemplo() {
  const prueba=(n,parte,hecho,signo,admitida=true)=>{
    const [documento,sha256]=DOCUMENTOS[n-1];
    return {id:`E${n}`,parte,documento,sha256,pagina:1,medio:'Registro sintético',
      hecho,signo,admision:admitida?'admitida':'pendiente',autentica:admitida,contradiccion:admitida,
      regla:'P1 · fundamento probatorio ficticio del taller'};
  };
  return {
    marco:'Caso enteramente sintético. Las reglas y documentos son supuestos didácticos sin efectos jurídicos.',
    partes:['A','B','C'],
    pruebas:[
      prueba(1,'A','H_AVISO','apoya'), prueba(2,'B','H_AVISO','refuta'),
      prueba(3,'C','H_AVISO','apoya'), prueba(4,'C','H_EXCEPCION','refuta'),
      prueba(5,'B','H_ENTREGA','apoya',false),
    ],
    hechos:[
      {id:'H_AVISO',descripcion:'El aviso hipotético fue registrado.',valoracion:'probado',estandar:'Estándar sintético de coherencia documental',
        motivo:'El juzgador sintético declara probado el supuesto al acoger E1 y E3; la objeción E2 fue examinada y rechazada en este ejercicio.'},
      {id:'H_EXCEPCION',descripcion:'Se produjo la excepción expresa al aviso.',valoracion:'refutado',estandar:'Estándar sintético de coherencia documental',
        motivo:'El juzgador sintético adopta la refutación E4 para el ejercicio.'},
      {id:'H_ENTREGA',descripcion:'Se efectuó la entrega simulada.',valoracion:'pendiente',estandar:'',motivo:''},
    ],
    reglas:[
      {id:'N_SUP',fuente:'S1 · fuente normativa sintética superior',rango:1,requiere:['H_AVISO'],excepciones:['H_EXCEPCION'],
        efecto:'prohibe',acto:'activar envío hipotético',superiores:[],revisada:true},
      {id:'N_INF',fuente:'S2 · fuente normativa sintética subordinada',rango:2,requiere:['H_AVISO'],excepciones:[],
        efecto:'permite',acto:'activar envío hipotético',superiores:['N_SUP'],revisada:true},
      {id:'N_ENTREGA',fuente:'S3 · fuente normativa sintética de registro',rango:2,requiere:['H_ENTREGA'],excepciones:[],
        efecto:'obliga',acto:'registrar constancia hipotética',superiores:[],revisada:true},
    ],
  };
}
