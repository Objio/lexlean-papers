import { revisar, construirLean, nombre, resumen, cambiosMinimos } from './revision.mjs';
import { censo } from './censo.mjs';

const OPCIONES=[['absent','Sin aportar'],['null','Desconocido'],['true','Sí'],['false','No']];
const ESTADOS={open:'Abierta',blocked:'Bloqueada',supported:'Activación condicional'};
const mayuscula=t=>t[0].toUpperCase()+t.slice(1);
const frase=t=>mayuscula(nombre(t.premise_id));
let clases;
function alternativas(goals){
  if(!clases){
    clases=new Map();
    for(const f of censo()){
      if(!clases.has(f.goals))clases.set(f.goals,[]);
      clases.get(f.goals).push(f.perfil);
    }
  }
  return clases.get(goals);
}
function guardarLean(nombre,lean){
  const a=document.createElement('a');
  a.href=URL.createObjectURL(new Blob([lean],{type:'text/plain;charset=utf-8'}));
  a.download=nombre;
  document.body.append(a);
  a.click();
  a.remove();
  setTimeout(()=>URL.revokeObjectURL(a.href),30000);
}

export function iniciarRevision({$,crear,ver,texto,lista,descargar}){
  const dialogo=$('dialogo-revision');
  const acciones=['recibo-revision','lean-revision','solicitud-revision'];
  let turno=0, base, contexto, enCurso;
  async function plantilla(){
    if(!base){
      base=await Promise.all(['base-revision.txt','base-registro.txt'].map(async nombre=>{
        const res=await fetch('./'+nombre,{credentials:'omit'});
        if(!res.ok)throw Error('Base Lean no disponible');
        return res.text();
      }));
    }
    return base;
  }
  function vaciar(){
    turno++;
    for(const id of acciones){
      $(id).disabled=true;
      $(id).onclick=null;
    }
    const estado=$('resultado-revision');
    delete estado.dataset.estado;
    delete estado.dataset.datos;
    texto('valor-revision','Comprobando…');
    texto('conclusion-revision','');
    for(const k of ['razones-revision','cambios-revision','cantidad-origenes','titulo-origenes',
      'ejemplo-origenes','texto-objetivos','datos-revision','error-revision'])$(k).replaceChildren();
    ver('error-revision',false);
    ver('coincidencias',false);
    ver('detalle-prueba',false);
  }
  function cerrar(){
    enCurso=null;
    if(dialogo.open)dialogo.close();
    vaciar();
    for(const k of ['premisas-revision','lectura-revision','pasaje-revision','fuente-revision'])$(k).replaceChildren();
    $('enlace-revision').removeAttribute('href');
    for(const e of dialogo.querySelectorAll('details'))e.open=false;
  }
  function limpiar(){
    cerrar();
    contexto=null;
    ver('ensayar',false);
  }
  function situar(s,sha){
    limpiar();
    if(s?.recibo?.status!=='candidate'||s.recibo.admitted||s.recibo.binding||s.recibo.proof_ref!==null)return;
    contexto={s,sha};
    ver('ensayar',true);
  }
  function defecto(){
    vaciar();
    base=null;
    texto('valor-revision','Sin verificar');
    texto('error-revision','No se pudo cotejar el documento, el perfil o la plantilla. Cierra la revisión y vuelve a intentarlo.');
    ver('error-revision',true);
  }
  function motivos(r){
    const lista=$('razones-revision');
    const etiquetas={unknown:'incertidumbre declarada',absent:'sin aportar',satisfied:'se cumple',blocks:'no se cumple'};
    for(const t of r.trace){
      const motivo=!t.expected && t.assumed!==null?(t.assumed?'excepción presente':'excepción descartada'):etiquetas[t.state];
      const li=crear('li');
      li.dataset.nota=t.state;
      li.append(crear('span',frase(t)+' · '+motivo));
      lista.append(li);
    }
  }
  function cambios(r){
    const zona=$('cambios-revision');
    const metas=r.model_result==='open'?['supported','blocked']:[
      r.model_result==='supported'?'blocked':'supported'];
    for(const meta of metas){
      const x=cambiosMinimos(r.locator.article,r.request.facts,meta);
      const h=crear('h4',meta==='supported'?'Para activar la vía':'Para bloquear la vía');
      const detalle=x.completando===null?'Para cambiar el resultado habría que rectificar un supuesto previo.':
        'Basta con aportar '+x.completando+(x.completando===1?' dato.':' datos.');
      const p=crear('p',detalle);
      const ul=crear('ul');
      for(const a of x.alternativas){
        const ruta=a.map(t=>nombre(t.premise_id)+' → '+(t.valor?'Sí':'No')+(t.rectifica?' (rectificar)':''));
        ul.append(crear('li',mayuscula(ruta.join(' · '))));
      }
      if(x.alternativas.length>1)p.append(' Cualquiera de estas opciones sirve.');
      const sub=crear('div');
      sub.append(h,p,ul);
      zona.append(sub);
    }
  }
  function explicar(r){
    const c=alternativas(r.goals);
    if(!c||!c.includes(r.locator.article))throw Error('Fuera del censo');
    const perfiles=[...new Set(c)].sort((x,y)=>x.localeCompare(y,'es',{numeric:true}));
    texto('cantidad-origenes',String(c.length));
    texto('titulo-origenes',c.length===1?'Una entrada compatible en el censo':'Entradas con los mismos tres objetivos');
    let frase=c.length===1?'Solo esta combinación produce esos tres objetivos en el catálogo.':
      perfiles.length>1?'Perfiles con ese cálculo · '+perfiles.join(', ')+'.':
      'Omitir una premisa y declararla desconocida genera los mismos objetivos.';
    if(perfiles.length>1&&c.length>perfiles.length)frase+=' Hay más de una forma de indicar incertidumbre.';
    texto('ejemplo-origenes',frase+' El registro distingue cada entrada.');
    ver('coincidencias',true);
  }
  async function calcular(){
    vaciar();
    const version=turno;
    if(!enCurso)return;
    const {s,sha}=enCurso;
    const preguntas=[...$('premisas-revision').querySelectorAll('select')];
    const facts=Object.fromEntries(preguntas.filter(el=>el.value!=='absent').map(el=>[el.name,JSON.parse(el.value)]));
    try{
      const req={documento:{sha256:sha,pagina:s.pagina,id:s.id},fragment:s.fragment,facts};
      const [r,txt]=await Promise.all([revisar(req),plantilla()]);
      if(version!==turno)return;
      if(r.compile_run_id!==s.recibo.compile_run_id||r.revision_id!==s.recibo.revision_id)throw Error('Origen');
      const lean=await construirLean(r,...txt);
      if(version!==turno||!dialogo.open)return;
      const prefijo='lexleanrd-'+r.locator.article+'-'+r.origin_id.slice(0,12);
      motivos(r);
      cambios(r);
      explicar(r);
      texto('valor-revision',ESTADOS[r.model_result]);
      texto('conclusion-revision',resumen(r));
      texto('texto-objetivos',r.goals+'\n\n'+r.resguardo);
      lista($('datos-revision'),[
        ['Entrada',r.origin_id],['PDF abierto',sha],['Pasaje',r.locator.passage_sha256],
        ['Revisión',r.revision_id],['Premisas',r.review_id],['Objetivos',r.goals_sha256],['Resguardo',r.resguardo_sha256],
        ['Posiciones',r.positions.map((x,i)=>i+' → '+x).join(' · ')]]);
      ver('detalle-prueba',true);
      $('recibo-revision').onclick=()=>descargar(prefijo+'.json',r);
      $('lean-revision').onclick=()=>guardarLean(prefijo+'.lean',lean);
      $('solicitud-revision').onclick=()=>descargar(prefijo+'-solicitud.json',r.request);
      for(const id of acciones)$(id).disabled=false;
      const estado=$('resultado-revision');
      estado.dataset.datos=preguntas.map(el=>el.value).join(',');
      estado.dataset.estado=r.model_result;
    }catch{if(version===turno)defecto()}
  }
  function abrir(){
    if(!contexto||dialogo.open)return;
    cerrar();
    enCurso=contexto;
    const {s}=contexto;
    const r=s.recibo;
    const paginas=s.pagina!==r.locator.page?'Extracto p. '+s.pagina+' · original p. '+r.locator.page:
      'Constitución 2024 · p. '+s.pagina;
    texto('fuente-revision','Art. '+r.locator.article+' · '+paginas);
    texto('pasaje-revision',s.fragment.texto);
    texto('lectura-revision',r.rule.reading);
    $('enlace-revision').href=r.edition.uri+'#page='+r.locator.page;
    for(const k of [...r.rule.requires,...r.rule.exceptions]){
      const etiqueta=crear('label');
      const titulo=crear('span',mayuscula(nombre(k)));
      const valor=crear('select');
      valor.name=k;
      for(const [v,t] of OPCIONES)valor.add(new Option(t,v));
      if(r.rule.exceptions.includes(k))titulo.append(crear('small','Bloquea si se confirma'));
      valor.onchange=calcular;
      etiqueta.append(titulo,valor);
      $('premisas-revision').append(etiqueta);
    }
    dialogo.showModal();
    dialogo.scrollTop=0;
    calcular();
  }
  $('ensayar').onclick=abrir;
  $('cerrar-revision').onclick=cerrar;
  dialogo.addEventListener('cancel',e=>{e.preventDefault();cerrar()});
  dialogo.addEventListener('click',e=>{
    if(e.target!==dialogo)return;
    const rect=dialogo.getBoundingClientRect();
    if(e.clientX<rect.left||e.clientX>rect.right||e.clientY<rect.top||e.clientY>rect.bottom)cerrar();
  });
  return {situar,limpiar,cerrar};
}
