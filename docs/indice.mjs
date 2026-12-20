import {compilarDerivacion,solicitudEjemplo,lecturaSalida} from './derivacion.mjs';

async function leerRecurso(ruta){
  const r=await fetch(ruta,{cache:'no-cache',credentials:'omit'});
  if(!r.ok)throw Error('Falta un recurso de la edición');
  return r;
}
async function cargarSerie(){
  return (await leerRecurso('./conocimiento.json')).json();
}

export async function calcularTablas(base){
  const tablas={};
  for(const clave of ['con_prioridad','sin_prioridad']){
    const a=solicitudEjemplo();
    if(clave==='sin_prioridad'){
      a.vinculo=null;
      a.caso.reglas[1].superiores=[];
    }
    const b=structuredClone(a);
    b.caso.reglas[1].requiere.push('H_EXCEPCION');
    b.revisiones.N_INF.fundamento='Variante del ejercicio que exige la excepción para permitir.';
    tablas[clave]=await Promise.all([a,b].map(async datos=>{
      const r=await compilarDerivacion(datos,base);
      if(r.estado!=='preparada')throw Error('No se puede contrastar este ejemplo');
      return {huella:r.huella,tabla:r.tabla};
    }));
  }
  return tablas;
}
async function generarTablas(){
  return calcularTablas(await (await leerRecurso('./base-lean.txt')).text());
}

const repo='https://github.com/Objio/lexlean-papers/blob/publicacion/';
const normal=s=>s.toLowerCase().normalize('NFD').replace(/\p{M}/gu,'').trim();
const etiqueta={
  desplazada:'desplazada', no_aplica:'inactiva', aplicable_condicional:'activa',
  exceptuada:'exceptuada', pendiente:'pendiente', conflicto:'en conflicto',
};
const verdad={probado:'Sí',refutado:'No'};
function cotejar(datos,tablas){
  for(const clave of ['con_prioridad','sin_prioridad']){
    const par=tablas[clave];
    if(par.length!==2 || datos.solicitudes[clave].length!==2 ||
       datos.filas!==4 || datos.desacuerdos_sin_prioridad!==1)throw Error('Dominio no registrado');
    for(const [j,ejemplo] of par.entries()){
      if(ejemplo.huella!==datos.solicitudes[clave][j]||ejemplo.tabla.length!==datos.filas)
        throw Error('La solicitud no pertenece a esta edición');
      for(const [i,f] of ejemplo.tabla.entries()){
        if(f.mascara!==i || !Object.hasOwn(lecturaSalida,f.resultado) ||
           f.reglas[0].id!=='N_INF' || !Object.hasOwn(etiqueta,f.reglas[0].estado) ||
           f.valoraciones.length!==2 ||
           !['H_AVISO','H_EXCEPCION'].every(id=>f.valoraciones.some(v=>v.id===id&&Object.hasOwn(verdad,v.estado)))||
           JSON.stringify(f.valoraciones)!==JSON.stringify(par[0].tabla[i].valoraciones))
          throw Error('Filas incompatibles');
      }
    }
    const distintos=par[0].tabla.filter((f,i)=>f.resultado!==par[1].tabla[i].resultado);
    if(distintos.length!==(clave==='con_prioridad'?0:datos.desacuerdos_sin_prioridad)||
        distintos.some(f=>f.mascara!==0))throw Error('Contraste discordante');
  }
}

export function iniciarSerie({$,crear,texto}){
  const buscar=$('indice-buscar'),articulo=$('indice-articulo'),tipo=$('indice-estado');
  const alternar=$('cambiar-preferencia');
  const resultados=$('resultados-serie');
  let catalogo,carga,indizadas,activo;
  function vinculo(nombre,ruta){
    const a=crear('a',nombre);
    a.href=repo+ruta;
    a.target='_blank';
    a.rel='noopener noreferrer';
    return a;
  }
  function pintar(tablas,prioridad){
    const [a,b]=tablas[prioridad?'con_prioridad':'sin_prioridad'];
    const cuerpo=$('modelos-identicos').tBodies[0];
    cuerpo.replaceChildren();
    for(const [i,f] of a.tabla.entries()){
      const g=b.tabla[i], tr=crear('tr');
      tr.dataset.fila=String(i);
      tr.dataset.distinto=String(f.resultado!==g.resultado);
      const celda=crear('th');
      celda.scope='row';
      for(const [id,concepto] of [['H_AVISO','Aviso'],['H_EXCEPCION','Excepción']]){
        const v=f.valoraciones.find(x=>x.id===id);
        celda.append(crear('span',concepto+' · '+verdad[v.estado]));
      }
      tr.append(celda);
      for(const fila of [f,g]){
        const r=crear('td');
        r.append(crear('strong',lecturaSalida[fila.resultado]),crear('span','Regla '+etiqueta[fila.reglas[0].estado]));
        tr.append(r);
      }
      cuerpo.append(tr);
    }
    alternar.textContent=prioridad?'Retirar la prioridad':'Restablecer la prioridad';
    texto('lectura-actual',prioridad?'Prevalece la prohibición':'Sin prioridad entre las reglas');
    texto('frase-contraste',prioridad?
      'Coinciden los cuatro resultados. En la primera fila, A activa el permiso y luego lo desplaza. En B queda inactivo para esos mismos hechos.':
      'Ahora difieren en la primera fila. En A entran en conflicto el permiso y la prohibición. En B solo se activa la prohibición.');
  }
  async function contrastar(){
    try{
      const tablas=await generarTablas();
      cotejar(catalogo.contraste,tablas);
      let prioridad=true;
      pintar(tablas,prioridad);
      alternar.disabled=false;
      alternar.onclick=()=>{prioridad=!prioridad;pintar(tablas,prioridad)};
    }catch{
      alternar.disabled=true;
      $('modelos-identicos').hidden=true;
      texto('frase-contraste','Ensayo suspendido.');
      texto('fallo-contraste','No se pudo cotejar el ejemplo con esta edición. Vuelve a cargar la página o revisa el protocolo.');
      $('fallo-contraste').hidden=false;
    }
  }

  function opcion(valor,titulo,selector){
    const o=crear('option',titulo);o.value=valor;selector.append(o);
  }
  function filtrar(){
    if(!indizadas)return;
    const palabras=normal(buscar.value).split(/\s+/);
    const lista=indizadas.filter(({f,contenido})=>(!articulo.value||articulo.value===f.paper)&&
      (!tipo.value||tipo.value===f.estado)&&palabras.every(p=>contenido.includes(p)));
    resultados.replaceChildren();
    for(const {f} of lista){
      const item=crear('details'),sum=crear('summary'),detalle=crear('div',undefined,'detalle-serie');
      item.dataset.seccion=f.id;
      sum.append(crear('span',f.id,'codigo-serie'),crear('span',f.pregunta,'pregunta-serie'),
        crear('span',f.etiqueta,'alcance-serie'));
      const datos=crear('dl');
      for(const [k,v] of [['Ejemplo',f.ejemplo],['Explicación',f.explicacion],
        ['Premisas',f.premisas.join(' · ')],['Afirmación',f.afirmacion],
        ['Límite',f.limite],['Réplica',f.nota_de_replica]]){
        if(v)datos.append(crear('dt',k),crear('dd',v));
      }
      const links=crear('div',undefined,'vinculos-serie');
      links.append(vinculo('Leer la sección ↗',f.evidencia+'#'+f.ancla));
      for(const m of f.materiales)links.append(vinculo(m.titulo+' ↗',m.ruta));
      const seguir=crear('div',undefined,'vinculos-serie continuar');
      seguir.append(crear('strong','Seguir leyendo'));
      for(const id of f.seguir){
        const otro=catalogo.secciones.find(x=>x.id===id);
        const boton=crear('button',id+' · '+otro.titulo);
        boton.type='button';boton.dataset.ir=id;boton.onclick=()=>abrir(id);
        seguir.append(boton);
      }
      detalle.append(crear('h4',f.titulo),datos,links,seguir);
      item.append(sum,detalle);
      resultados.append(item);
    }
    texto('cuenta-serie',lista.length?(lista.length===1?'1 sección':lista.length+' secciones'):
      'Sin coincidencias. Prueba con otra palabra o limpia los filtros.');
  }
  function reiniciar(){
    buscar.value=articulo.value=tipo.value='';
    filtrar();
  }
  function abrir(id){
    reiniciar();
    const item=[...resultados.children].find(x=>x.dataset.seccion===id);
    if(!item)return;
    item.open=true;
    if(location.hash!=='#'+id)history.replaceState(null,'','#'+id);
    item.querySelector('summary').focus({preventScroll:true});
    item.scrollIntoView({block:'start',behavior:'instant'});
  }
  function limpiarAncla(){
    if(/^#P[1-5]\.[1-7]$/.test(location.hash))history.replaceState(null,'','#biblioteca');
  }
  async function montar(){
    catalogo=await cargarSerie();
    if(catalogo.edicion!==2||catalogo.validacion_juridica!=='pendiente'||
      catalogo.estudios.length!==5||catalogo.secciones.length!==31)throw Error('Edición incompleta');
    indizadas=catalogo.secciones.map(f=>({f,contenido:normal([f.id,f.titulo,f.pregunta,f.ejemplo,
      f.explicacion,...f.premisas,f.afirmacion,f.limite,f.nota_de_replica,f.etiqueta,
      ...f.materiales.map(m=>m.titulo)].join(' '))}));
    for(const e of catalogo.estudios){
      opcion(e.paper,e.paper+' · '+e.titulo,articulo);
      const caja=crear('article'),enlaces=crear('div',undefined,'vinculos-serie');
      enlaces.append(vinculo('Leer','papers/'+e.paper+'.md'),vinculo('PDF ↗','papers/'+e.paper+'.pdf'));
      caja.append(crear('span',e.paper,'codigo-serie'),crear('h4',e.titulo),enlaces);
      $('papers').append(caja);
    }
    for(const [estado,etiqueta] of new Map(catalogo.secciones.map(f=>[f.estado,f.etiqueta])))
      opcion(estado,etiqueta,tipo);
    for(const filtro of [buscar,tipo,articulo])filtro.oninput=()=>{limpiarAncla();filtrar()};
    $('indice-reset').onclick=()=>{limpiarAncla();reiniciar();buscar.focus()};
    filtrar();
    await contrastar();
  }
  return async destino=>{
    activo=destino;
    try{
      carga??=montar();
      await carga;
      if(activo!==destino||$('recorrido').hidden)return;
      if(destino==='biblioteca')$('biblioteca').scrollIntoView({block:'start',behavior:'instant'});
      else if(destino!=='recorrido')abrir(destino);
    }catch{
      texto('cuenta-serie','No se pudo abrir la edición. Comprueba la conexión y vuelve a cargar la página.');
      texto('frase-contraste','El ensayo requiere el índice completo.');
      for(const e of [buscar,tipo,articulo,$('indice-reset')])e.disabled=true;
    }
  };
}
