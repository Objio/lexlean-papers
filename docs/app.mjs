import {archivoPDF, convertir} from './fuente.mjs';
import {iniciarRevision} from './revision-ui.mjs';
import {modeloVoto} from './segmentos.mjs';
import {iniciarExpediente} from './expediente.mjs';
import {iniciarRecorrido} from './recorrido.mjs';

import {iniciarDesempate} from './desempate.mjs';

const $=id=>document.getElementById(id);
const crear=(nombre,texto,clase)=>{
  const n=document.createElement(nombre);
  if (texto!==undefined) n.textContent=texto;
  if (clase) n.className=clase;
  return n;
};
const texto=(id,t)=>{$(id).textContent=t;};
const ver=(id,v)=>{$(id).hidden=!v;};
const normal=t=>t.normalize('NFD').replace(/\p{M}/gu,'').toLowerCase().trim();
function lista(dl,items){
  dl.replaceChildren();
  for(const [llave,valor] of items){
    if(valor!==undefined && valor!==null && valor!==''){
      dl.append(crear('dt',llave),crear('dd',valor));
    }
  }
}
function descargar(nombre,datos){
  const b=new Blob([JSON.stringify(datos,null,2)+'\n'],{type:'application/json;charset=utf-8'});
  const a=crear('a');
  a.href=URL.createObjectURL(b);
  a.download=nombre;
  document.body.append(a);
  a.click();
  a.remove();
  setTimeout(()=>URL.revokeObjectURL(a.href),60000);
}
const comunes={$,crear,texto,ver,lista,descargar};
const revision=iniciarRevision(comunes);
const expediente=iniciarExpediente(comunes);
const recorrido=iniciarRecorrido(comunes);
const desempate=iniciarDesempate(comunes,async ()=>{
  const r=await fetch('./conocimiento.json',{cache:'no-cache',credentials:'omit'});
  if(!r.ok)throw Error('Falta el registro');
  return (await r.json()).desempate;
});

function vista(destino){
  if(destino==='revision'){
    vista('pdf');
    if(segmento?.recibo?.status==='candidate')$('ensayar').click();
    else if(!salida&&!documento&&$('progreso').hidden){
      const turno=numero+1;
      abrir(null,true).then(()=>{
        if(numero===turno&&salida?.identificacion.clase==='extracto'&&
          segmento?.fragment.localizador==='69.10'&&!$('pdf').hidden)$('ensayar').click();
      });
    }
    return;
  }
  const serie=destino==='biblioteca'||/^P[1-5]\.[1-7]$/.test(destino);
  const consejo=destino==='desempate';
  const id=serie?'recorrido':consejo?'voto':destino;
  if(!['pdf','voto','casos','recorrido'].includes(id))return;
  if(id!=='pdf')revision.cerrar();
  for(const b of document.querySelectorAll('[data-vista]')){
    const activa=b.dataset.vista===id;
    b.setAttribute('aria-pressed',String(activa));
    ver(b.dataset.vista,activa);
  }
  if(location.hash!=='#'+destino)history.replaceState(null,'','#'+destino);
  if(id==='recorrido')recorrido.mostrar(destino);
  if(id==='voto')desempate().then(()=>{
    if(location.hash==='#desempate'&&!$('voto').hidden)
      $('desempate').scrollIntoView({block:'start',behavior:'instant'});
  });
  if(!serie&&!consejo)window.scrollTo({top:0,behavior:'instant'});
}
for(const b of document.querySelectorAll('[data-vista],[data-cambiar]')){
  b.addEventListener('click',()=>vista(b.dataset.vista||b.dataset.cambiar));
}

let numero=0, pagina=1, paginaAncla=1, documento=null, salida=null, segmento=null, tarea=null, dibujando=0;
let entradas=[],soloDisposiciones=false;
function soltar(){
  revision.limpiar();
  const previo=documento;
  numero++;
  dibujando++;
  tarea?.cancel();
  documento=salida=segmento=tarea=null;
  paginaAncla=1;
  entradas=[];soloDisposiciones=false;
  $('ver-disposiciones').setAttribute('aria-pressed','false');
  ver('ver-disposiciones',false);
  texto('ver-disposiciones','');
  $('volver-disposicion').onclick=null;
  ver('volver-disposicion',false);
  if(previo)previo.destroy().catch(()=>{});
  const canvas=$('folio');
  canvas.width=canvas.height=0;
  delete canvas.dataset.pagina;
  for(const id of ['enlaces-disposicion','volver-disposicion','tramos-sueltos','tramos-titulo','lista','origen','sha','archivo-nombre','documento-estado','advertencia','json','ref',
    'estado','razon','extracto','atributos','aviso','sin-folio','mensaje-progreso','pagina','cuenta']){
    $(id).replaceChildren();
  }
  $('filtro').value='';
  $('archivo').value='';
  for(const el of $('resultado').querySelectorAll('details'))el.open=false;
  for(const id of ['resultado','progreso','aviso','sin-folio'])ver(id,false);
  ver('intro',true); ver('anzuelo',true);
}
function advertir(s){
  texto('aviso',s);ver('aviso',true);
}
async function dibujar(n){
  if(!documento || n<1 || n>documento.numPages)return;
  const ahora=++dibujando, actual=documento;
  tarea?.cancel();
  pagina=n;
  const folio=salida?.folios_impresos[n-1];
  texto('pagina','Página '+pagina+' de '+documento.numPages+(folio?' · Folio '+folio:''));
  $('atras').disabled=n<=1; $('despues').disabled=n>=documento.numPages;
  ver('volver-ancla',segmento && n!==paginaAncla);
  ver('sin-folio',false);
  $('folio').hidden=true;
  delete $('folio').dataset.pagina;
  try{
    const pg=await actual.getPage(n);
    if(ahora!==dibujando)return;
    const vista=pg.getViewport({scale:1});
    const scale=Math.min(2.5,1450/Math.max(vista.width,1),2200/Math.max(vista.height,1));
    const vp=pg.getViewport({scale});
    const c=crear('canvas');
    c.height=Math.max(1,Math.round(vp.height));c.width=Math.max(1,Math.round(vp.width));
    tarea=pg.render({canvasContext:c.getContext('2d'),viewport:vp});
    await tarea.promise;
    if(ahora!==dibujando)return;
    const destino=$('folio');
    destino.width=c.width;destino.height=c.height;
    destino.getContext('2d').drawImage(c,0,0);
    destino.setAttribute('aria-label','Página '+n+' del PDF. Lectura extraída a continuación.');
    destino.dataset.pagina=String(n);
    destino.hidden=false;
    destino.parentElement.scrollTop=0;
    tarea=null;
  }catch(error){
    if(ahora!==dibujando||error.name==='RenderingCancelledException')return;
    texto('sin-folio','No se pudo mostrar la página '+n+'. Comprueba el documento original antes de usar este pasaje.');
    ver('sin-folio',true);
  }
}
const razones={
  quarantine:'Referencia en cuarentena. Requiere comprobar el original.',
  unmapped:'La fuente o el localizador carecen de una referencia registrada.',
  ambiguous_anchor:'Hay más de una referencia para esta clave.',
  text_mismatch:'El pasaje no coincide con el texto del catálogo. Revisa cortes, notas y versión.',
  untyped_anchor:'El pasaje coincide y falta una lectura formal revisada.',
};
const muestra=t=>t.length?t.join('\n'):'Sin identificar';
function mostrar(s,salto=null){
  revision.situar(salto?null:s,salida.sha256);
  segmento=s;
  paginaAncla=salto?.link.pagina??s.pagina;
  const enlaces=$('enlaces-disposicion'),regreso=$('volver-disposicion');
  ver('volver-disposicion',!!salto);
  enlaces.replaceChildren();
  regreso.onclick=null;
  regreso.textContent='';
  for(const link of s.enlaces||[]){
    const destino=salida.segmentos.find(x=>x.fragment.localizador===link.localizador);
    const etiqueta='Art. '+link.localizador+(link.literal?' · literal '+link.literal+')':'');
    const b=crear('button','Ver '+etiqueta+' · p. '+link.pagina+' →','linea');
    b.addEventListener('click',()=>{
      mostrar(destino,{origen:s,link,etiqueta});
      regreso.focus({preventScroll:true});
    });
    enlaces.append(b);
  }
  if(salto){
    regreso.textContent='← '+salto.origen.id+' · '+salto.etiqueta;
    regreso.onclick=()=>{
      mostrar(salto.origen);
      enlaces.querySelector('button')?.focus({preventScroll:true});
    };
  }
  $('trasladar').textContent=salto?.link.literal?'Revisar numeral completo en un expediente →':'Revisar en un expediente →';
  $('descargar-uno').textContent=salto?.link.literal?'Descargar el numeral completo ↓':'Descargar fragmento para el compilador ↓';
  const r=s.recibo, a=s.propuesta, f=s.fragment, candidato=r?.status==='candidate';
  for(const b of $('lista').children)if(b.tagName==='BUTTON')b.setAttribute('aria-pressed',String(b.dataset.id===s.id));
  texto('ref',s.nombre?s.nombre+' · '+s.id:(f.localizador.startsWith('p.')?'Página '+s.pagina:'Artículo '+f.localizador));
  texto('estado',salto?'Remisión cotejada · sin regla':s.nombre?'Sin regla · texto cotejado':candidato?'Candidato · pendiente de revisión':'Borrador · sin cotejo suficiente');
  $('estado').classList.toggle('reconocida',candidato);
  const explicacion=salto?(salto.link.literal?'Se resalta el literal citado. El registro y la descarga abarcan el numeral completo.':'El enlace identifica el pasaje citado. Su aplicación sigue en revisión.'):s.nombre?'El texto coincide con los límites y la huella de esta edición.':candidato?
    ('Pasaje cotejado en el artículo '+r.locator.article+', p. '+r.locator.page+' de la edición de referencia. '+(r.rule?.reading||'')):
    (razones[r?.reason]||'Sin recibo del compilador para este tramo.');
  texto('razon',[explicacion,s.borrador.notaModalidad,...s.avisos].filter(Boolean).join(' '));
  const intervalo=salto?.link.intervalo;
  if(intervalo){
    const {inicio,fin}=intervalo;
    $('extracto').replaceChildren(document.createTextNode(f.texto.slice(0,inicio)),
      crear('mark',f.texto.slice(inicio,fin)),document.createTextNode(f.texto.slice(fin)));
  }else texto('extracto',f.texto);
  $('extracto').scrollTop=0;
  lista($('atributos'),[
    ['En este archivo',s.pagina===s.fin?'Página '+s.pagina:'Páginas '+s.pagina+' a '+s.fin],
    [s.nombre?'Señal lingüística':'Modalidad',({garantia:'Garantía',prohibicion:'Prohibición',obligacion:'Obligación',competencia:'Competencia'})[r?.rule?.source_modality]||r?.rule?.source_modality||a.modalidad],
    ['Folio impreso',salida.folios_impresos[(salto?.link.pagina??s.pagina)-1]],
    ['Referencia temporal',s.marcas_temporales?.join('\n')],
    ['En la extracción',s.ubicacion?'líneas '+s.ubicacion.desde+'–'+s.ubicacion.hasta:null],
    ['Quién',r?.rule?.actor],
    ['Acción',r?.rule ? [r.rule.action,r.rule.object].filter(Boolean).join(' ') : null],
    [salto?.link.literal?'En el numeral':'Condiciones',r?.rule?.requires?.length?r.rule.requires.join(', ').replaceAll('_',' ').replaceAll('actuacion','actuación'):muestra(a.condiciones)],
    ['Excepciones',muestra(a.excepciones)],
    ['Remisiones',s.enlaces?.length?s.enlaces.map(l=>l.localizador+(l.literal?' · literal '+l.literal+')':'')).join(', '):muestra(a.remisiones)],
    ['Vigencia','Pendiente de acreditar'],
  ]);
  texto('json',JSON.stringify(s,null,2));
  $('descargar-uno').disabled=r===null;
  $('regla').querySelector('details').open=false;
  $('regla').scrollTop=0;
  if(intervalo){
    const caja=$('extracto');
    const marca=caja.querySelector('mark');
    caja.scrollTop=marca.getBoundingClientRect().top-caja.getBoundingClientRect().top-3;
  }
  dibujar(paginaAncla);
}
function filtrar(){
  const q=normal($('filtro').value);
  const filtradas=entradas.filter(x=>(!soloDisposiciones||x.s.ubicacion)&&(!q||x.indice.includes(q)));
  if(q) {
    const peso=({s})=>normal(s.fragment.localizador)===q?2:(s.nombre&&normal(s.nombre).includes(q)?1:0);
    filtradas.sort((a,b)=>peso(b)-peso(a));
  }
  texto('cuenta',String(filtradas.length));
  const div=$('lista');div.replaceChildren();div.scrollTop=0;
  let offset=0;
  function mas(){
    for(const {s} of filtradas.slice(offset,offset+100)){
      const b=crear('button'), ref=s.fragment.localizador;
      b.dataset.id=s.id;
      b.setAttribute('aria-pressed',String(segmento?.id===s.id));
      b.append(crear('strong',s.nombre?s.id+' · '+s.nombre:(ref.startsWith('p.')?'Página '+s.pagina:'Art. '+ref)),
        crear('small','p. '+s.pagina+(s.recibo?.status==='candidate'?' · Candidato':' · Revisión')));
      b.addEventListener('click',()=>{
        mostrar(s);
        if(matchMedia('(max-width:750px)').matches)$('regla').scrollIntoView({block:'start'});
      });
      div.append(b);
    }
    offset+=100;
    if(offset<filtradas.length){
      const b=crear('button','Mostrar más pasajes');
      b.onclick=()=>{b.remove();mas();};div.append(b);
    }
  }
  mas();
  if(!filtradas.length)div.append(crear('p','No hay pasajes que coincidan.'));
  return filtradas;
}
$('ver-disposiciones').onclick=()=>{
  if(!salida?.disposiciones?.length)return;
  soloDisposiciones=!soloDisposiciones;
  $('ver-disposiciones').setAttribute('aria-pressed',String(soloDisposiciones));
  texto('ver-disposiciones',soloDisposiciones?'Ver todos los pasajes':'Disposiciones ('+salida.disposiciones.length+')');
  $('filtro').value='';
  const opciones=filtrar();
  mostrar(opciones[0].s);
};

async function abrir(file,ejemplo=false){
  soltar();
  const turno=numero;
  ver('intro',false);ver('anzuelo',false);ver('progreso',true);
  texto('mensaje-progreso','Comprobando el PDF…');
  try{
    if(ejemplo){
      const respuesta=await fetch('./ejemplo.pdf',{credentials:'omit'});
      if(!respuesta.ok)throw Error('No se pudo cargar el PDF del ejemplo.');
      file=new File([await respuesta.blob()],'Artículo 69.10 · Extracto didáctico.pdf',{type:'application/pdf'});
    }
    if(turno!==numero)return;
    const {pdf,sha}=await archivoPDF(file);
    if(turno!==numero){await pdf.destroy();return}
    documento=pdf;
    const resultado=await convertir(pdf,sha,info=>{
      if(turno===numero)texto('mensaje-progreso',info);
    },()=>turno!==numero);
    if(turno!==numero)return;
    salida=resultado;
    const adicionales=resultado.disposiciones||[];
    const n=resultado.segmentos.length+adicionales.length;
    if(adicionales.length){
      ver('ver-disposiciones',true);
      texto('ver-disposiciones','Disposiciones ('+adicionales.length+')');
    }
    const cotejados=resultado.segmentos.filter(x=>x.recibo?.status==='candidate');
    texto('archivo-nombre',file.name);
    texto('documento-estado',[resultado.paginas+' pág.',n+' pasajes',cotejados.length+' candidatos'].join('  ·  '));
    const avisos=[];
    if(resultado.identificacion.clase==='extracto')avisos.push('Este extracto ocupa una página. El artículo original está en la página 24 de la Constitución de 2024.');
    if(resultado.identificacion.clase==='desconocida')avisos.push('PDF fuera del catálogo. Puedes revisar y exportar borradores. La procedencia y la vigencia siguen pendientes.');
    if(resultado.sin_texto.length)avisos.push('Páginas sin texto extraíble que requieren revisión u OCR — '+resultado.sin_texto.join(', ')+'.');
    const sueltos=resultado.sin_clasificar;
    ver('sin-clasificar',sueltos.length>0);
    texto('tramos-titulo',sueltos.length+' tramos fuera de los artículos · ver texto y página');
    const selector=$('tramos-sueltos');
    function tramos(inicio){
      for(const {pagina:p,desde,hasta,texto:t} of sueltos.slice(inicio,inicio+40)){
        const linea=crear('article');
        const boton=crear('button','Página '+p+' · líneas '+desde+'–'+hasta,'texto');
        boton.onclick=()=>dibujar(p);
        linea.append(boton,crear('p',t));
        selector.append(linea);
      }
      if(inicio+40<sueltos.length){
        const mas=crear('button','Ver más tramos','linea');
        mas.onclick=()=>{mas.remove();tramos(inicio+40)};
        selector.append(mas);
      }
    }
    if(sueltos.length)tramos(0);
    entradas=[...resultado.segmentos,...adicionales].map(s=>({s,indice:normal(s.fragment.localizador+' '+(s.nombre||'')+' '+s.fragment.texto)}));
    const ambiguos=entradas.filter(x=>x.s.avisos.length).length;
    if(ambiguos)avisos.push(ambiguos+' pasajes tienen advertencias de lectura.');
    texto('advertencia',avisos.join(' '));
    texto('origen',resultado.origen+' · Huella SHA-256 del archivo abierto');
    texto('sha',sha);
    ver('progreso',false);ver('resultado',true);
    filtrar();
    mostrar(cotejados[0]||resultado.segmentos[0]);
    document.querySelector('#lista [aria-pressed="true"]')?.scrollIntoView({block:'nearest'});
    if(!$('pdf').hidden)window.scrollTo({top:0,behavior:'instant'});
  }catch(e){
    if(turno!==numero)return;
    soltar();
    advertir(ejemplo?'El PDF de ejemplo no se pudo leer. '+e.message:
      (/PDF|texto|pasaje|páginas|OCR|cabecera|sesión|lectura/.test(e.message)?e.message:'El PDF no se pudo procesar. Comprueba que se puede leer.'));
  }
}
$('filtro').oninput=filtrar;
$('atras').onclick=()=>dibujar(pagina-1); $('despues').onclick=()=>dibujar(pagina+1);
$('volver-ancla').onclick=()=>{if(segmento)dibujar(paginaAncla)};
$('limpiar').onclick=$('cancelar-lectura').onclick=()=>{soltar();$('seleccionar').focus()};
$('descargar').onclick=()=>{if(salida)descargar('lexleanrd-'+salida.sha256.slice(0,12)+'.json',salida)};
$('descargar-uno').onclick=()=>{if(segmento?.recibo)descargar('lexleanrd-'+segmento.id+'.json',{fragment:segmento.fragment,facts:{}})};
$('trasladar').onclick=()=>{
  if(segmento&&expediente.borrador(segmento)){
    vista('casos');
    $('expediente').scrollIntoView({block:'start'});
  }
};
$('seleccionar').onclick=()=>$('archivo').click();
$('ejemplo').onclick=()=>abrir(null,true);
$('archivo').onchange=()=>{const f=$('archivo').files[0];if(f)abrir(f)};
for(const tipo of ['dragover','drop'])document.addEventListener(tipo,e=>{
  if(e.dataTransfer?.types?.includes('Files'))e.preventDefault();
});
$('zona').ondragover=e=>{e.preventDefault();$('zona').classList.add('arrastrando')};
$('zona').ondragleave=e=>{if(!$('zona').contains(e.relatedTarget))$('zona').classList.remove('arrastrando')};
$('zona').ondrop=e=>{
  e.preventDefault();$('zona').classList.remove('arrastrando');
  const fs=e.dataTransfer?.files;
  if(fs?.length===1)abrir(fs[0]);
  else advertir('Arrastra un solo PDF. Para aportar varias piezas, abre Expedientes.');
};

function puntos(el,m,p,v){
  const fragmento=document.createDocumentFragment();
  for(let i=0;i<m;i++)fragmento.append(crear('span',undefined,i<v?'si':i<p?'otro':'ausente'));
  el.classList.toggle('muchos',m>64);
  el.replaceChildren(fragmento);
  el.setAttribute('aria-hidden','true');
}
function votacion(){
  const m=Number($('miembros').value);
  $('presentes').max=m;
  const p=Number($('presentes').value);
  $('favor').max=p;
  const v=Number($('favor').value);
  for(const k of ['miembros','presentes','favor'])$( 'n'+k ).value=$(k).value;
  const a=modeloVoto(m,p,v);
  puntos($('grande'),m,p,v);
  const asistencia=Math.floor(m/2)+1;
  const minimo=Math.floor(2*p/3)+1;
  const inclusivo=Math.ceil(2*p/3);
  const resultado=!a.quorum?
    'Falta quórum. '+(asistencia-p===1?'Se necesita un presente más.':'Faltan '+(asistencia-p)+' presentes.'):
    a.estricto?'Se cumplen ambas lecturas.':a.inclusivo?'Solo pasa la lectura inclusiva.':'Faltan votos en ambas lecturas.';
  texto('dictamen',v+' de '+p+' a favor. '+resultado);
  const meta=Math.max(p,asistencia);
  const necesarios=Math.max(0,Math.floor(2*meta/3)+1-v);
  lista($('controles'),[
    ['Quórum',p+' de '+m+' · Mínimo '+asistencia],
    ['Más de dos tercios',p?'Desde '+minimo+' votos':'Sin votantes'],
    ['Al menos dos tercios',p?'Desde '+inclusivo+' votos':'Sin votantes'],
    ['Para pasar el filtro estricto',a.decisionEstricta?'Ya se alcanza.':
      'Con '+meta+' presentes, '+(necesarios?necesarios+' votos favorables adicionales.':'los votos actuales bastan.')],
  ]);
}
function ejemploVoto(p,v){
  $('miembros').value=32;$('presentes').max=32;$('presentes').value=p;$('favor').max=p;$('favor').value=v;votacion();
}
for(const id of ['miembros','presentes','favor'])$(id).oninput=votacion;
$('unanimidad').onclick=()=>ejemploVoto(16,16);
$('igualdad').onclick=()=>ejemploVoto(18,12);
puntos($('mini-hemiciclo'),32,16,16);
votacion();

window.addEventListener('hashchange',()=>vista(location.hash.slice(1)));
vista(location.hash.slice(1));
