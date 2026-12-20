import {compilarDerivacion,lecturaSalida,solicitudEjemplo} from './derivacion.mjs';
import {normalizarActo} from './casos.mjs';

const estados=['sinDato','afirmada','negada','conflicto'];
const opciones=estados.map(x=>[x,{sinDato:'Sin determinar',afirmada:'Afirmada',negada:'Negada',conflicto:'En conflicto'}[x]]);
const archivoBase=new URL('./base-lean.txt',import.meta.url);

function guardarLean(codigo){
  const enlace=document.createElement('a');
  enlace.href=URL.createObjectURL(new Blob([codigo],{type:'text/plain;charset=utf-8'}));
  enlace.download='instancia.lean';
  document.body.append(enlace);enlace.click();enlace.remove();
  setTimeout(()=>URL.revokeObjectURL(enlace.href),60000);
}

function pares(caso){
  const grupos=new Map();
  for(const r of caso.reglas){
    if(typeof r.acto!=='string'||!r.acto.trim())continue;
    const k=normalizarActo(r.acto);
    if(!grupos.has(k))grupos.set(k,[]);
    grupos.get(k).push(r);
  }
  return [...grupos.values()].flatMap(rs=>{
    const a=rs.find(r=>r.efecto==='permite'),b=rs.find(r=>r.efecto==='prohibe');
    return rs.length===2&&a&&b?[{a,b}]:[];
  });
}

export function mostrarDerivacion(cuerpo,{crear,boton,campo,marcar,aviso,fila,descargar},sesion,ejemplo){
  const caso=sesion.caso;
  const disponibles=pares(caso);
  const panel=crear('section',undefined,'tarjeta derivacion');
  panel.id='derivacion';
  panel.append(crear('div','Comprobación formal  /  Lean 4','rotulo'),
    crear('h3','¿Qué resultado puedes demostrar?'));
  cuerpo.append(panel);
  if(!disponibles.length){
    panel.append(aviso('Para este análisis se necesita un permiso y una prohibición sobre el mismo acto. El mapa conserva todas las reglas.'));
    return;
  }
  panel.append(crear('p','Compara las dos reglas y descubre el camino más corto a cada resultado. Cada valoración que inviertas cuenta una sola vez, incluso cuando ambas reglas la utilizan.'));
  const zona=crear('div');
  if(disponibles.length>1){
    panel.append(campo('Acto que vas a examinar','0',valor=>montar(disponibles[Number(valor)]),{
      opciones:disponibles.map(({a},i)=>[String(i),a.acto]),id:'elegir-par'}));
  }
  panel.append(zona);
  montar(disponibles[0]);

  function montar({a,b}){
    zona.replaceChildren();
    const muestra=ejemplo?solicitudEjemplo():null;
    const prioridad=Boolean(a.superiores.length||b.superiores.length);
    const k=muestra?.claves[a.id]??{jurisdiccion:'',version:'',acto:a.acto,sujeto:'',momento:'',proposicion:''};
    const v=muestra?.vinculo??{primera:a.id,segunda:b.id,directa:'sinDato',inversa:'sinDato',
      revisado:false,fundamento:{documento:'',pagina:null,localizador:''}};
    const control={confirmado:!!muestra};
    const salida=crear('div');
    salida.id='resultado-lean';salida.setAttribute('aria-live','polite');
    let revision=0;
    const limpiar=()=>{revision++;salida.replaceChildren();iniciar.disabled=false;iniciar.textContent='Preparar derivación en Lean'};
    const vincular=(o,c)=>valor=>{o[c]=valor;limpiar()};
    const llaves=fila(ejemplo?'Ver las premisas del ejercicio':'Definir el contexto común',!ejemplo);
    llaves.id='clave-lean';
    const campos=crear('div',undefined,'campos');
    campos.append(
      campo('Jurisdicción',k.jurisdiccion,vincular(k,'jurisdiccion'),{id:'jurisdiccion-lean'}),
      campo('Versión del marco común',k.version,vincular(k,'version')),
      campo('Sujeto',k.sujeto,vincular(k,'sujeto')),
      campo('Fecha de aplicación',k.momento,vincular(k,'momento'),{tipo:'date'}),
      campo('Proposición que se afirma y se niega',k.proposicion,vincular(k,'proposicion'),{amplio:true}),
    );
    llaves.append(campos,marcar('He cotejado ambas reglas y sus alcances. Se oponen sobre la misma proposición, acto, sujeto y momento.',
      control.confirmado,vincular(control,'confirmado'),'oposicion-lean'));
    if(prioridad){
      const f=v.fundamento;
      const g=crear('div',undefined,'campos');
      g.append(campo('Prioridad de '+a.id+' sobre '+b.id,v.directa,vincular(v,'directa'),{opciones,id:'directa-lean'}),
        campo('Prioridad de '+b.id+' sobre '+a.id,v.inversa,vincular(v,'inversa'),{opciones,id:'inversa-lean'}),
        campo('Documento que fundamenta la prioridad',f.documento,vincular(f,'documento')),
        campo('Página',f.pagina,vincular(f,'pagina'),{tipo:'number',max:1000000}),
        campo('Localizador del pasaje',f.localizador,vincular(f,'localizador'),{amplio:true}));
      llaves.append(g,marcar('Revisé el fundamento y la aplicabilidad de esta prioridad en ambos sentidos.',
        v.revisado,vincular(v,'revisado'),'fundamento-lean'));
    }else llaves.append(aviso('No se declaró una prioridad. Si las dos reglas se activan, el resultado será un conflicto.'));
    const par=crear('div',undefined,'par-lean');
    par.append(crear('strong',a.acto),crear('span',a.id+' permite','pos-lean'),crear('span',b.id+' prohíbe','neg-lean'));
    const iniciar=boton('Preparar derivación en Lean',preparar,'btn','preparar-lean');
    zona.append(par,llaves,iniciar,salida);

    async function preparar(){
      const id=++revision;
      const vigente=()=>salida.isConnected&&id===revision;
      const s=structuredClone({schema:'lexleanrd.derivacion/1',caso,revisiones:Object.fromEntries(sesion.revisiones),
        claves:{[a.id]:{...k},[b.id]:{...k}},oposicionConfirmada:control.confirmado,
        vinculo:prioridad?{...v,clave:{...k}}:null});
      iniciar.disabled=true;iniciar.textContent='Calculando escenarios…';salida.replaceChildren();
      try{
        const resp=await fetch(archivoBase,{credentials:'omit',referrerPolicy:'no-referrer'});
        if(!resp.ok)throw Error('base');
        const resultado=await compilarDerivacion(s,await resp.text());
        if(!vigente())return;
        if(resultado.estado!=='preparada'){rechazo(resultado.razon);return}
        explicar(resultado,salida);
      }catch{
        if(vigente())rechazo('No se pudo preparar la derivación local. Verifica la disponibilidad de la plantilla y vuelve a intentarlo.');
      }finally{
        if(vigente()){iniciar.disabled=false;iniciar.textContent='Preparar derivación en Lean'}
      }
    }
    function rechazo(mensaje){
      const alerta=crear('p',mensaje,'alerta');alerta.id='rechazo-lean';salida.replaceChildren(alerta);
    }
  }

  function explicar(r,salida){
    const cab=crear('div',undefined,'cab-lean');
    cab.append(crear('div','Resultado condicional','rotulo'),crear('h3',lecturaSalida[r.resultado]),
      crear('p',r.hechos.length+' hechos  ·  '+r.tabla.length+' escenarios  ·  '+
        (r.minimo===null?'Sin cambio de efecto posible':r.minimo+' '+(r.minimo===1?'cambio mínimo':'cambios mínimos'))));
    const matriz=crear('div');matriz.id='objetivos-lean';
    for(const key of ['afirmada','negada','sinDato','conflicto']){
      const meta=r.objetivos[key];
      const c=crear('div',undefined,'meta-lean');c.dataset.objetivo=key;
      const etiqueta=meta.minimo===null?'Inalcanzable':meta.minimo===0?'Actual':meta.minimo+' '+(meta.minimo===1?'cambio':'cambios');
      c.append(crear('strong',lecturaSalida[key]),crear('span',etiqueta));
      for(const f of meta.alternativas)if(f.cambios.length)c.append(crear('small','Invertir '+f.cambios.join(' y ')));
      matriz.append(c);
    }
    const t=crear('table');t.id='tabla-lean';
    const tit=crear('tr');
    for(const x of ['Valoraciones invertidas','Resultado'])tit.append(crear('th',x));
    const head=crear('thead');head.append(tit);t.append(head);
    const cuerpo=crear('tbody');
    const pasos=crear('div',undefined,'escena-lean');
    pasos.id='pasos-lean';pasos.setAttribute('role','status');
    const etiquetas={aplicable_condicional:'Activa',exceptuada:'Exceptuada',no_aplica:'Inactiva',
      desplazada:'Desplazada',conflicto:'En conflicto'};
    const nombres=new Map(r.entrada.caso.hechos.map(h=>[h.id,h.descripcion]));
    const botones=[];
    function elegir(f){
      for(const b of botones)b.setAttribute('aria-pressed',String(Number(b.dataset.mascara)===f.mascara));
      const porQue=crear('div',undefined,'campos');
      for(const x of f.reglas){
        const g=crear('div',undefined,'razon-lean');
        g.append(crear('strong',x.id+' · '+(etiquetas[x.estado]||x.estado)),crear('p',x.explicacion));porQue.append(g);
      }
      const lista=crear('ul');
      for(const x of f.valoraciones){
        const li=crear('li');
        li.append(crear('strong',x.estado==='probado'?'Se acepta. ':'Se refuta. '),
          crear('span',nombres.get(x.id)+' ('+x.id+')'));
        if(f.cambios.includes(x.id))li.append(crear('small','  ·  Inversión hipotética'));
        lista.append(li);
      }
      pasos.replaceChildren(crear('div',(f.mascara?'Hipótesis':'Expediente inicial')+'  /  '+lecturaSalida[f.resultado],'rotulo'),lista,porQue);
    }
    for(const f of r.tabla){
      const tr=crear('tr'),td=crear('td');
      const nombre=f.cambios.join(' + ')||'Ninguna';
      const b=boton(nombre,()=>elegir(f),'elegir-inversion');
      b.dataset.mascara=f.mascara;b.setAttribute('aria-controls','pasos-lean');botones.push(b);
      td.append(b);
      tr.append(td,crear('td',lecturaSalida[f.resultado]));cuerpo.append(tr);
    }
    elegir(r.tabla[0]);
    t.append(cuerpo);
    const tabla=fila('Todos los escenarios · '+r.tabla.length,true);
    tabla.append(aviso('Selecciona una fila para ver qué ocurrió con cada regla.'),t,pasos);
    const codigo=fila('Ver la demostración propuesta');
    const pre=crear('pre',r.lean.slice(r.lean.indexOf('namespace LexLean.Instancia')));
    pre.tabIndex=0;codigo.append(pre);
    const instrucciones=fila('Cómo comprobarla en tu equipo');
    const fuente=crear('a','Abrir el repositorio público');
    fuente.href='https://github.com/Objio/lexlean-papers';fuente.target='_blank';fuente.rel='noopener noreferrer';
    instrucciones.append(crear('p','Desde una copia del repositorio, con Python, Node y Lean, deja los dos archivos en el directorio raíz y ejecuta el comprobador.'),fuente,
      crear('pre','python comprobar_caso.py solicitud.json --cotejar instancia.lean'),
      aviso('El verificador reconstruye el código, coteja los bytes y exige que Lean acepte cada prueba. El identificador de la entrada debe coincidir con el que aparece aquí.'));
    const descargas=crear('div',undefined,'acciones');
    descargas.append(boton('Descargar .lean ↓',()=>guardarLean(r.lean),'btn','guardar-lean'),
      boton('Descargar solicitud JSON ↓',()=>descargar('solicitud.json',r.entrada),'linea','guardar-solicitud'));
    const huella=crear('code',r.huella);huella.id='huella-lean';
    const prosa=fila('Leer el razonamiento en prosa');prosa.append(crear('p',r.prosa,'prosa-lean'));
    salida.append(cab,matriz,tabla,prosa,codigo,
      crear('p','Pendiente de verificación en Lean. El JSON incluye los datos declarados del expediente. Consérvalo en privado.','aviso-lean'),
      descargas,instrucciones,crear('span','SHA-256 de la solicitud canónica','rotulo'),huella);
  }
}
