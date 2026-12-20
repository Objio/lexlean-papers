import {evaluarTiempo} from './tiempo.mjs';
import {modeloVoto,lectura} from './segmentos.mjs';
import {huella} from './fuente.mjs';
import {casoEjemplo} from './casos.mjs';
import {mapaActivacion,contrafactualesMinimos} from './mapa.mjs';

const nombres=['¿Qué puede demostrar una máquina sobre el derecho?',
  'Del documento a una regla que pueda discutirse',
  'Qué conserva un compilador jurídico',
  'Qué se pierde al simplificar una regla jurídica',
  'Cómo comparar una motivación judicial con una derivación formal'];
const repo='https://github.com/Objio/lexlean-papers/blob/publicacion/';
const estados=[
  ['Sin dato','Ninguna pieza sostiene una de las posiciones. Falta información para decidir.'],
  ['Afirmada · V','Solo hay respaldo a favor. La conclusión depende de la admisión de la pieza A.'],
  ['Negada · F','Solo hay respaldo en contra. El dato negativo tiene su propio soporte, la pieza B.'],
  ['Conflicto','Las piezas A y B sostienen posiciones incompatibles. Ambas quedan visibles y se suspende la certificación.'],
];
const estado=(v,f)=>estados[Number(v)+2*Number(f)];
const ambito={jurisdiccion:'Ordenamiento ficticio',sujeto:'Persona A',acto:'dar aviso',proposicion:'aviso permitido'};
const hash=t=>huella(new TextEncoder().encode(t));
async function pasaje(id,version,fecha,intervalo,sentido){
  const obra='Ensayo sobre un aviso';
  const fuente='Ficha ficticia de vigencia '+version;
  return {id,referencia:{...ambito,tipo:'norma ficticia',documento:obra,version,
    sha256:await hash(obra+' · '+version),localizador:id},
    sentido,intervalo,evidencia:intervalo?{id:'EV-'+id,fuente,sha256:await hash(fuente),fecha}:null};
}
const titulosTiempo={
  tension_review:'Dos pasajes aplicables en tensión',
  applicability_unknown:'Hay que comprobar la vigencia',
  aplicabilidad_declarada:'Aplicación según las fechas declaradas',
  sin_pasajes:'Ningún pasaje confirmado para esa fecha',
  invalido:'Revisa las fechas del ejemplo',
};
function niveles(r){
  if(!r||r.protocolo!=='lexleanrd.laboratorio/1'||!Array.isArray(r.etapas)||r.etapas.length!==9||
      r.validacion_juridica!=='pendiente')throw Error('Recibo fuera del contrato');
  const prev=new Map();
  for(const [i,f] of r.etapas.entries()){
    if(f.id!=='B'+i || !['verde','rojo','bloqueado'].includes(f.estado)||!Array.isArray(f.requiere)||
       !f.requiere.every(id=>prev.has(id))||!f.titulo||!f.criterio)throw Error('Etapa inválida');
    const bloqueos=f.requiere.filter(id=>prev.get(id)!=='verde');
    if((bloqueos.length>0)!==(f.estado==='bloqueado')||
      JSON.stringify(bloqueos)!==JSON.stringify(f.bloqueada_por))throw Error('Dependencia inválida');
    if(f.estado==='verde'&&(!/^[0-9a-f]{64}$/.test(f.sha256)||!(f.controles>0)))throw Error('Resultado sin huella');
    prev.set(f.id,f.estado);
  }
  if([...prev.values()].every(c=>c==='verde')!==r.tecnica_completa)throw Error('Recorrido inconsistente');
  return r.etapas;
}
export function iniciarRecorrido({$,crear,texto}){
  let cargado=false, revision=0;
  function enlace(rotulo,ruta){
    const a=crear('a',rotulo);
    a.href=ruta;a.target='_blank';a.rel='noopener noreferrer';
    return a;
  }
  function logica(){
    const [a,b]=estado($('soporte-v').checked,$('soporte-f').checked);
    texto('estado-logico',a);texto('motivo-logico',b);
  }
  $('soporte-v').onchange=$('soporte-f').onchange=logica;
  logica();
  async function tiempo(){
    const turno=++revision;
    try{
      const e1={desde:'2025-01-01',hasta:'2025-07-01'};
      const e2={desde:'2025-07-01',hasta:null};
      const pasajes=[pasaje('A','E1','2025-01-01',e1,'favorable'),
        pasaje('B','E2','2025-06-30',e2,'restrictiva')];
      if($('otra-lectura').checked)pasajes.push(pasaje('C','E2','2025-06-30',e2,'favorable'));
      if($('fecha-ausente').checked)pasajes.push(pasaje('D','E3','2025-07-01',null,'favorable'));
      const q={fecha:$('fecha-hecho').value,corte:$('fecha-corte').value,ambito,pasajes:await Promise.all(pasajes)};
      if(turno!==revision)return;
      const r=evaluarTiempo(q),dest=$('salida-tiempo');
      dest.replaceChildren(crear('h3',titulosTiempo[r.estado]));
      for(const p of r.pasajes){
        const row=crear('div',undefined,'pasaje-tiempo');
        row.append(crear('strong',p.referencia.version+' · '+p.id+' · '+p.sentido),
          crear('span',p.explicacion));
        row.dataset.estado=p.estado;
        dest.append(row);
      }
      for(const d of r.diagnosticos)dest.append(crear('p',d));
      const codigo=crear('details');
      codigo.append(crear('summary','Ver las claves, fechas y huellas del ejemplo'),crear('pre',JSON.stringify(r,null,2)));
      dest.append(codigo);
    }catch{if(turno===revision)texto('salida-tiempo','No se pudo evaluar esta combinación de fechas.')}
  }
  for(const id of ['fecha-hecho','fecha-corte','otra-lectura','fecha-ausente'])$(id).onchange=tiempo;
  function presentar(r){
    const etapas=niveles(r);
    const total=etapas.filter(f=>f.estado==='verde').length;
    texto('resumen-pruebas',total+' de '+etapas.length+' etapas técnicas en verde');
    texto('detalle-evidencia','Resultado publicado con Lean '+(r.lean||'sin identificar')+'. La validación jurídica externa sigue pendiente. Abre una etapa para ver su criterio, sus dependencias y su huella.');
    const cont=$('trayecto');
    const l=crear('label','Simula el fallo de una etapa');
    const elegir=crear('select');elegir.id='ensayar-fallo';
    elegir.append(new Option('Ver el recorrido publicado',''));
    for(const t of etapas)elegir.append(new Option(t.id+' · '+t.titulo,t.id));
    l.append(elegir);
    const zona=crear('div',undefined,'etapas');
    const aviso=crear('p');aviso.setAttribute('role','status');aviso.id='bloqueos';
    cont.replaceChildren(l,aviso,zona);
    function pintar(){
      zona.replaceChildren();
      const freno=elegir.value,previos=new Set();
      for(const t of etapas){
        const padres=t.requiere.filter(x=>previos.has(x));
        const color=padres.length?'bloqueado':freno===t.id?'rojo':t.estado;
        if(color!=='verde')previos.add(t.id);
        const elemento=crear('details',undefined,'etapa '+color);
        elemento.dataset.etapa=t.id;
        const cab=crear('summary');
        cab.append(crear('span',t.id),crear('span',t.titulo),crear('strong',color));
        elemento.append(cab,crear('p',t.criterio));
        elemento.append(crear('p',t.requiere.length?'Requiere '+t.requiere.join(' y ')+'.':'Este control no tiene predecesores.'));
        if(padres.length)elemento.append(crear('p','Se detiene por '+padres.join(' y ')+'.'));
        if(t.sha256)elemento.append(crear('small','SHA-256 de la ejecución publicada'),crear('code',t.sha256));
        zona.append(elemento);
      }
      aviso.textContent=freno?'Simulación local. '+[...previos].join(', ')+' quedan fuera de avance. El recibo publicado se conserva.':'';
    }
    elegir.onchange=pintar;pintar();
  }
  async function evidencia(){
    try{
      const r=await fetch('./evidencia.json',{cache:'no-store',credentials:'omit'});
      if(!r.ok)throw Error();
      presentar(await r.json());
      cargado=true;
    }catch{
      texto('detalle-evidencia','El recibo no está disponible o no es consistente. Comprueba la versión en el repositorio antes de atribuirle un resultado.');
      $('trayecto').replaceChildren();
    }
  }

  function controles(){
    const revisar=(flag,m)=>{if(!flag)throw new Error(m)};
    try{
      revisar(estado(false,false)[0]==='Sin dato' && estado(true,true)[0]==='Conflicto'&&
        estado(true,false)[0]==='Afirmada · V'&&estado(false,true)[0]==='Negada · F','polaridades');
      let n=0,f=0;
      for(let m=1;m<=32;m++)for(let p=0;p<=m;p++)for(let v=0;v<=p;v++){
        const a=modeloVoto(m,p,v);n++;
        revisar(a.quorum===(p>=Math.floor(m/2)+1)&&a.estricto===(v>=Math.floor(2*p/3)+1),'frontera de votación');
        if(a.estricto&&!a.quorum)f++;
      }
      revisar(n===6544&&f===591,'recuento de votos');
      revisar(lectura('No podrá hacerlo.').modalidad==='prohibición','negación');
      const c=casoEjemplo(), m=mapaActivacion(c);
      revisar(m.estado==='parcial'&&m.evaluacion.consecuencias[0].efecto==='prohibe','expediente');
      const cambios=contrafactualesMinimos(c,{acto:'activar envío hipotético',hipotesis:[
        {hecho:'H_AVISO',valor:'refutado',motivo:'Variación sintética'},
        {hecho:'H_EXCEPCION',valor:'probado',motivo:'Variación sintética'}]});
      revisar(cambios.exhaustivo&&cambios.minCambios===1&&cambios.alternativas.length===2,'cambios mínimos');
      texto('resultado-local','Controles locales superados. Cuatro estados, '+n.toLocaleString('es-DO')+
        ' votaciones, '+f+' contraejemplos, una negación y dos cambios mínimos. Para repetir las pruebas de Lean usa el protocolo del repositorio.');
    }catch(e){texto('resultado-local','Se detuvo la comprobación local en '+e.message+'.')}
  }
  $('local-ver').onclick=controles;
  function biblioteca(){
    if($('papers').children.length)return;
    for(const [i,t] of nombres.entries()){
      const nombre='P'+(i+1);
      const articulo=crear('article',undefined,'estudio');
      const video=crear('video');
      video.controls=true;video.preload='none';video.playsInline=true;
      video.setAttribute('aria-label','Vídeo de 50 segundos sobre '+t);
      const track=crear('track');track.kind='captions';track.srclang='es';track.label='Español';track.src='./videos/'+nombre+'.vtt';
      video.src='./videos/'+nombre+'.mp4';
      video.append(track);
      video.addEventListener('play',()=>{for(const v of $('papers').querySelectorAll('video'))if(v!==video)v.pause()});
      const info=crear('div'),acciones=crear('div',undefined,'acciones');
      acciones.append(enlace('Leer',repo+'papers/'+nombre+'.md'),enlace('PDF',repo+'papers/'+nombre+'.pdf'),
        enlace('Transcripción',repo+'docs/videos/'+nombre+'.md'));
      info.append(crear('span',nombre+' · 50 s','rotulo'),crear('h3',t),acciones);
      articulo.append(video,info);
      $('papers').append(articulo);
    }
  }
  return {
    mostrar(){tiempo();biblioteca();if(!cargado)evidencia()},
    pausar(){for(const v of $('papers').querySelectorAll('video'))v.pause()},
  };
}
