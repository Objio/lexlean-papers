import {mostrarDerivacion} from './derivacion-ui.mjs';
import {casoEjemplo,normalizarActo} from './casos.mjs';
import {mapaActivacion,contrafactualesMinimos} from './mapa.mjs';
import {archivoPDF,efectoPropuesto} from './fuente.mjs';
import {fechaISO} from './tiempo.mjs';

const ids=['parte','prueba','hecho','fuente','regla','acto'];
const nombres={parte:'Partes',prueba:'Pruebas',hecho:'Hechos',fuente:'Fuentes',regla:'Reglas',acto:'Actos'};
const palabra=s=>String(s??'').replaceAll('_',' ').replace(/\bprohibe\b/g,'prohíbe');
const estados={parcial:'Decisión parcial',invalido:'Revisión necesaria',abstencion:'Abstención',condicional:'Resultado condicional',conflicto:'Conflicto'};
const opciones={
  signo:[['apoya','Apoya'],['refuta','Refuta']],
  admision:[['pendiente','Pendiente'],['admitida','Admitida'],['excluida','Excluida']],
  valoracion:[['pendiente','Pendiente'],['probado','Probado'],['refutado','Refutado'],['controvertido','Controvertido']],
  efecto:[['permite','Permite'],['prohibe','Prohíbe'],['obliga','Obliga']],
};
const requisitos=[['identidad','Edición y pasaje cotejados'],['competencia','Competencia comprobada'],
 ['vigencia','Vigencia en la fecha del hecho comprobada'],['alcance','Mismo sujeto, acto y ámbito'],
 ['supuesto','Supuestos y excepciones revisados'],['prioridad','Prioridades y su fundamento revisados']];
const nuevoRegistro=()=>({marco:'',partes:['A','B'],hechos:[],pruebas:[],reglas:[]});
const valores=xs=>xs.map(x=>[x,x]);
const opcionesDe=xs=>valores(xs.map(x=>x.id));
const proximo=(xs,prefijo)=>{
  let i=1;
  while(xs.some(x=>x.id===prefijo+i))i++;
  return prefijo+i;
};
const representacion=c=>JSON.stringify(c);
function ejercicioFechado(){
  const c=casoEjemplo();
  for(const r of c.reglas)r.fechaAplicacion='2024-06-30';
  return c;
}
const fichaNueva=()=>({fundamento:'',fecha:'',version:'',origen:null});
const modelo=()=>({caso:nuevoRegistro(),revisiones:new Map(),paginas:new Map()});

export function iniciarExpediente({$,crear,texto,ver,descargar}){
  let sesion=modelo(),caso=sesion.caso,tab='mapa',ejercicio=false,cambios=false,turno=0;
  let nodoElegido=null,ultimaBusqueda=null,perfil=null,subiendo=false;
  const zona=$('expediente');
  const boton=(t,fun,clase='linea',id)=>{
    const b=crear('button',t,clase);b.type='button';b.onclick=fun;
    if(id)b.id=id;
    return b;
  };
  const mensaje=(t='')=>{texto('error-caso',t);ver('error-caso',!!t)};
  const aviso=t=>crear('p',t,'nota');
  function campo(t,valor,fn,config={}){
    const label=crear('label',undefined,'campo'+(config.amplio?' amplio':''));
    const titulo=crear('span',t);
    const el=crear(config.opciones?'select':config.largo?'textarea':'input');
    if(config.id)el.id=config.id;
    if(config.opciones){
      if(config.vacio||!config.opciones.some(([v])=>v===valor))el.append(new Option(config.vacio||'Seleccionar…',''));
      for(const [id,txt] of config.opciones)el.append(new Option(txt,id));
    }else if(config.largo){
      el.rows=3;el.maxLength=5000;
    }else{
      el.type=config.tipo||'text';el.maxLength=500;
      if(config.tipo==='number'){el.min='1';if(config.max)el.max=String(config.max)}
    }
    el.value=valor??'';
    el.autocomplete='off';
    if(config.ejemplo)el.placeholder=config.ejemplo;
    el.addEventListener(config.opciones?'change':'input',()=>{
      const v=el.value;
      if(config.tipo==='number'){
        fn(el.validity.valid&&v?Number(v):null);
      }else fn(v);
    });
    label.append(titulo,el);
    return label;
  }
  function marcar(t,v,fn,id){
    const el=crear('input');el.type='checkbox';el.checked=!!v;if(id)el.id=id;
    el.onchange=()=>fn(el.checked);
    const l=crear('label',undefined,'marca-caso');l.append(el,crear('span',t));return l;
  }
  function grupo(t,opciones,lista,fn){
    const bloque=crear('fieldset',undefined,'campo');bloque.append(crear('legend',t));
    if(!opciones.length)bloque.append(aviso('Todavía no hay opciones.'));
    for(const [id,titulo] of opciones){
      bloque.append(marcar(titulo,lista.includes(id),v=>{
        if(v&&!lista.includes(id))lista.push(id);
        else if(!v&&lista.includes(id))lista.splice(lista.indexOf(id),1);
        fn();
      }));
    }
    return bloque;
  }
  function fila(t,abierto=false){
    const d=crear('details',undefined,'pieza');
    d.append(crear('summary',t));d.open=abierto;return d;
  }
  function permiso(){
    return !cambios||window.confirm('Al sustituir el expediente se perderán los cambios locales sin descargar. ¿Continuar?');
  }
  function abrir(entorno,modo='mapa',demo=false){
    turno++;sesion=entorno;caso=entorno.caso;
    ejercicio=demo;tab=modo;cambios=false;nodoElegido=null;
    ultimaBusqueda=null;subiendo=false;mensaje();
    ver('expediente',true);pintar();
  }
  function actualizar(){
    ultimaBusqueda=null;
    for(const r of caso.reglas){
      const fecha=sesion.revisiones.get(r.id)?.fecha;
      if(fechaISO(fecha))r.fechaAplicacion=fecha;
      else {delete r.fechaAplicacion; r.revisada=false;}
    }
    perfil=mapaActivacion(caso);
    if(!$('resumen-caso'))return;
    const panel=$('resumen-caso'),e=perfil.evaluacion;
    const cantidades=[caso.partes.length+' partes',caso.pruebas.length+' piezas',
      caso.hechos.length+' hechos',caso.reglas.length+' reglas'];
    const titulo=crear('h2',estados[e.estado]||palabra(e.estado));
    if(!caso.reglas.length)titulo.textContent='Sin reglas para evaluar';
    panel.replaceChildren(crear('div',cantidades.join('  ·  '),'rotulo'),titulo);
    if(e.consecuencias.length){
      for(const c of e.consecuencias){
        const p=crear('p',undefined,'resultado-acto');
        p.append(crear('strong',c.regla+' · '+palabra(c.efecto)+' '),crear('span',c.acto));
        panel.append(p);
      }
    }else panel.append(crear('p','Ninguna consecuencia afirmada. La ausencia de una conclusión deja la cuestión abierta.'));
    if(e.diagnosticos.length){
      const d=fila('Qué falta revisar · '+e.diagnosticos.length,e.estado==='invalido');
      const ul=crear('ul');for(const t of e.diagnosticos)ul.append(crear('li',t));
      d.append(ul);panel.append(d);
    }
    if(e.conflictos.length){
      for(const c of e.conflictos)panel.append(crear('p',c.explicacion,'alerta'));
    }
    if($('descargar-caso'))$('descargar-caso').disabled=subiendo;
  }
  function editar(){cambios=true;actualizar()}
  function ir(destino){tab=destino;pintar();$('pestanas-caso').scrollIntoView({block:'start'})}
  function grabar(){
    if(subiendo)return;
    const {evaluacion,...mapa}=perfil;
    const registro={schema:'lexleanrd.expediente/1',binding:false,proof_ref:null,admitted:false,
      origen:ejercicio?'Ejercicio sintético con posibles modificaciones':'Declaraciones locales por revisar',
      caso,evaluacion,mapa,contrafactual:ultimaBusqueda,
      revisiones:Object.fromEntries(sesion.revisiones),paginas:Object.fromEntries(sesion.paginas),
      alcance:'Se exportan las declaraciones y las huellas, sin los PDF. Revise el registro antes de compartirlo.'};
    descargar('lexleanrd-expediente.json',registro);
  }
  function pintar(){
    zona.replaceChildren();
    const top=crear('div',undefined,'acciones cabecera-caso');
    top.append(boton('Descargar expediente ↓',grabar,'btn','descargar-caso'),
      boton('Quitar expediente',()=>{
        if(!permiso())return;
        turno++;sesion=modelo();caso=sesion.caso;perfil=ultimaBusqueda=null;cambios=false;
        nodoElegido=null;subiendo=false;zona.replaceChildren();ver('expediente',false);mensaje();
        $('registro').value='';
      },'texto'));
    const resumen=crear('div',undefined,'resumen-caso');resumen.id='resumen-caso';
    const nota=aviso((ejercicio?'Ejercicio ficticio. ':'')+'Cada resultado depende de las declaraciones del expediente. Los documentos se leen localmente. El JSON incluye los nombres y los datos introducidos, sin las páginas del PDF.');
    const nav=crear('div',undefined,'acciones tabs-caso');nav.id='pestanas-caso';
    const cuerpo=crear('div',undefined,'panel-caso');cuerpo.id='taller';
    for(const [id,t] of [['mapa','Mapa de activación'],['hechos','Partes y hechos'],['pruebas','Pruebas'],['reglas','Normas y prelación']]){
      const b=boton(t,()=>ir(id),'linea','tab-'+id);b.setAttribute('aria-pressed',String(tab===id));
      b.disabled=subiendo;nav.append(b);
    }
    zona.append(top,resumen,nota,nav,cuerpo);
    actualizar();
    if(tab==='mapa')vistaMapa(cuerpo);
    if(tab==='hechos')hechos(cuerpo);
    if(tab==='pruebas')pruebas(cuerpo);
    if(tab==='reglas')reglas(cuerpo);
  }
  function reabrirHecho(id){
    const h=caso.hechos.find(x=>x.id===id);
    if(h){h.valoracion='pendiente';h.estandar='';h.motivo=''}
  }
  function invalidarReglas(h){
    for(const r of caso.reglas){
      if(!h||r.requiere.includes(h)||r.excepciones.includes(h)){
        r.revisada=false;
        const datos=sesion.revisiones.get(r.id);
        if(datos)for(const [key] of requisitos)datos[key]=false;
      }
    }
  }
  function hechos(cuerpo){
    const bloque=crear('section',undefined,'tarjeta edicion');
    bloque.append(crear('h3','Marco de comparación'),
      campo('Jurisdicción, versión, sujetos, acto y fecha',caso.marco,v=>{
        caso.marco=v;invalidarReglas();editar();
      },{largo:true,id:'marco'}),aviso('Usa identificadores seudónimos. Al cambiar el marco se retira la revisión de las reglas.'));
    const row=crear('div',undefined,'acciones');
    for(const parte of caso.partes){
      const chip=crear('span',undefined,'parte-chip');chip.append(crear('span','Parte '+parte));
      if(caso.partes.length>1&&!caso.pruebas.some(p=>p.parte===parte)){
        const b=boton('×',()=>{caso.partes.splice(caso.partes.indexOf(parte),1);editar();pintar()},'texto');
        b.setAttribute('aria-label','Quitar parte '+parte);chip.append(b);
      }
      row.append(chip);
    }
    row.append(boton('Añadir parte',()=>{
      let n=0,etiqueta;
      do{etiqueta=n<26?String.fromCharCode(65+n):'P'+(n+1);n++}while(caso.partes.includes(etiqueta));
      caso.partes.push(etiqueta);editar();pintar();
    },'linea','agregar-parte'));
    bloque.append(crear('h3','Partes'),row);
    cuerpo.append(bloque);
    const acc=crear('div',undefined,'acciones');
    acc.append(crear('h3','Hechos en discusión'),boton('Añadir hecho',()=>{
      caso.hechos.push({id:proximo(caso.hechos,'H'),descripcion:'',valoracion:'pendiente',estandar:'',motivo:''});
      editar();pintar();
      cuerpoNuevo().querySelector('details.pieza:last-of-type textarea')?.focus();
    },'btn','agregar-hecho'));
    cuerpo.append(acc,aviso('Una pieza puede apoyar o refutar un hecho. La valoración pertenece al revisor. Explica las razones y menciona los identificadores de las pruebas de ambas posiciones.'));
    for(const [i,h] of caso.hechos.entries()){
      const d=fila(h.id+' · '+(h.descripcion||'Describir hecho'),i===caso.hechos.length-1);
      const div=crear('div',undefined,'campos');
      const guardar=k=>v=>{h[k]=v;editar()};
      div.append(campo('Qué se alega',h.descripcion,v=>{
        h.descripcion=v;reabrirHecho(h.id);invalidarReglas(h.id);
        d.querySelector('summary').textContent=h.id+' · '+(v||'Describir hecho');
        const el=d.querySelector('[data-valoracion]');if(el)el.value='pendiente';
        for(const el of d.querySelectorAll('[data-motivo]'))el.value='';
        editar();
      },{largo:true,amplio:true}));
      const seleccion=campo('Valoración',h.valoracion,guardar('valoracion'),{opciones:opciones.valoracion});
      seleccion.querySelector('select').dataset.valoracion='1';
      div.append(seleccion);
      for(const [key,t] of [['estandar','Estándar de prueba aplicado'],['motivo','Motivación de la valoración']]){
        const c=campo(t,h[key],guardar(key),{largo:key==='motivo',amplio:key==='motivo'});
        c.querySelector('input,textarea').dataset.motivo='1';div.append(c);
      }
      const pruebas=caso.pruebas.filter(p=>p.hecho===h.id);
      d.append(div,aviso(pruebas.length?'Piezas vinculadas · '+pruebas.map(p=>p.id+' ('+p.signo+')').join(', '):'Sin pruebas vinculadas.'));
      if(!pruebas.length&&!caso.reglas.some(r=>[...r.excepciones,...r.requiere].includes(h.id))){
        d.append(boton('Quitar hecho',()=>{caso.hechos.splice(i,1);editar();pintar()},'texto'));
      }
      cuerpo.append(d);
    }
    cuerpo.append(boton('Revisar las pruebas →',()=>ir('pruebas'),'texto'));
  }
  function cuerpoNuevo(){return $('taller')}
  function pruebas(cuerpo){
    const abrir=crear('section',undefined,'tarjeta edicion');
    const tipos=crear('div',undefined,'campos');
    const p=campo('Parte que aporta el paquete',caso.partes[0],()=>{},{
      opciones:valores(caso.partes),id:'quien-aporta'});
    const h=campo('Hecho al que se refiere',caso.hechos[0]?.id,()=>{},
      {opciones:caso.hechos.map(h=>[h.id,h.id+' · '+h.descripcion]),id:'vincular-hecho'});
    tipos.append(p,h);abrir.append(crear('h3','Aportar documentos por parte'),tipos);
    const selector=crear('input');selector.type='file';selector.accept='application/pdf,.pdf';
    selector.id='pruebas-pdf';selector.multiple=true;selector.hidden=true;
    const b=boton('Elegir uno o varios PDF',()=>selector.click(),'btn','adjuntar-piezas');
    abrir.append(aviso('Las piezas quedan pendientes. Selecciona la página, identifica el medio y valora la admisión. Si cambias una prueba, se reabre la valoración del hecho.'));
    if(!caso.hechos.length){
      b.disabled=true;
      abrir.append(boton('Define primero el hecho →',()=>ir('hechos'),'texto'));
    }
    const estado=crear('p',undefined,'nota');estado.setAttribute('role','status');
    abrir.append(b,selector,estado);cuerpo.append(abrir);
    selector.onchange=async()=>{
      const files=Array.from(selector.files??[]);
      selector.value='';
      if(!files.length||subiendo||!caso.hechos.length)return;
      const parte=$('quien-aporta').value,hecho=$('vincular-hecho').value,ahora=turno;
      subiendo=true;mensaje();b.disabled=true;$('descargar-caso').disabled=true;
      for(const el of zona.querySelectorAll('button,input,textarea,select'))el.disabled=true;
      try{
        const lote=[];
        for(const [i,f] of files.entries()){
          estado.textContent='Leyendo pieza '+(i+1)+' de '+files.length+'…';
          const {pdf,sha}=await archivoPDF(f);
          const paginas=pdf.numPages;
          await pdf.destroy();
          if(ahora!==turno)return;
          if(!Number.isSafeInteger(paginas)||paginas<1)throw Error('No se pudo comprobar la paginación.');
          if(lote.some(p=>p.sha===sha))throw Error('Una misma pieza se repite en el paquete. Elige una sola copia.');
          lote.push({nombre:f.name,sha,paginas});
        }
        for(const x of lote){
          const id=proximo(caso.pruebas,'E');
          caso.pruebas.push({id,parte,hecho,documento:x.nombre,sha256:x.sha,pagina:null,medio:'',
            signo:'',admision:'pendiente',autentica:false,contradiccion:false,regla:''});
          sesion.paginas.set(id,x.paginas);
        }
        reabrirHecho(hecho);cambios=true;
      }catch(e){if(ahora===turno)mensaje('No se incorporó el paquete. '+e.message)}
      finally{if(ahora===turno){subiendo=false;pintar()}}
    };
    for(const [i,x] of caso.pruebas.entries()){
      const tope=sesion.paginas.get(x.id);
      const d=fila(x.id+' · Parte '+x.parte+' · '+x.documento,i===caso.pruebas.length-1);
      d.dataset.prueba=x.id;
      d.append(aviso('SHA-256 · '+x.sha256+(tope?' · '+tope+' pág.':'')));
      const grid=crear('div',undefined,'campos');
      function cambio(k){
        return v=>{
          reabrirHecho(x.hecho);
          x[k]=v;
          if(k==='hecho')reabrirHecho(x.hecho);
          if(['pagina','parte','hecho','signo','medio','regla','autentica','contradiccion'].includes(k)){
            x.admision='pendiente';
            grid.querySelector('[data-admision]').value='pendiente';
          }
          d.querySelector('summary').textContent=x.id+' · Parte '+x.parte+' · '+x.documento;
          editar();
        };
      }
      grid.append(campo('Aportada por',x.parte,cambio('parte'),{opciones:valores(caso.partes)}),
        campo('Hecho',x.hecho,cambio('hecho'),{opciones:opcionesDe(caso.hechos)}),
        campo('Página'+(tope?' (1–'+tope+')':''),x.pagina,cambio('pagina'),{tipo:'number',max:tope}),
        campo('Medio de prueba',x.medio,cambio('medio')),
        campo('Sentido',x.signo,cambio('signo'),{opciones:opciones.signo,vacio:'Sin valorar'}),
        campo('Regla probatoria y motivo de la decisión',x.regla,cambio('regla'),{largo:true,amplio:true}),
        marcar('Autenticidad valorada',x.autentica,cambio('autentica')),
        marcar('Contradicción garantizada',x.contradiccion,cambio('contradiccion')));
      const a=campo('Admisión',x.admision,cambio('admision'),{opciones:opciones.admision});
      a.querySelector('select').dataset.admision='1';grid.append(a);
      d.append(grid,boton('Retirar pieza',()=>{
        reabrirHecho(x.hecho);caso.pruebas.splice(i,1);sesion.paginas.delete(x.id);editar();pintar();
      },'texto'));cuerpo.append(d);
    }
    cuerpo.append(boton('Valorar los hechos →',()=>ir('hechos'),'texto'));
  }
  function nuevaRegla(){
    return {id:proximo(caso.reglas,'R'),fuente:'',acto:'',rango:null,efecto:'',requiere:[],
      excepciones:[],superiores:[],revisada:false};
  }
  function reglas(cuerpo){
    const bar=crear('div',undefined,'acciones');
    bar.append(crear('h3','Reglas del expediente'),boton('Agregar norma',()=>{
      const r=nuevaRegla();caso.reglas.push(r);sesion.revisiones.set(r.id,fichaNueva());
      editar();pintar();
      cuerpoNuevo().querySelector('details.pieza:last-of-type textarea')?.focus();
    },'btn','agregar-regla'));
    cuerpo.append(bar,aviso('Un rango menor indica mayor jerarquía. Para preferir una regla hay que declarar también el vínculo y su fundamento. Cada enlace de prioridad exige un mismo acto, sujeto, fecha de aplicación y ámbito. Registra las excepciones como hechos y valora su presencia o refutación.'));
    for(const [i,r] of caso.reglas.entries()){
      const d=fila(r.id+' · '+(r.acto||'Regla pendiente'),i===caso.reglas.length-1);
      d.dataset.regla=r.id;
      const f=sesion.revisiones.get(r.id)||fichaNueva();
      sesion.revisiones.set(r.id,f);
      if(f.origen){
        const detalle=fila('Borrador importado del PDF',true);
        detalle.append(aviso('Pasaje de origen · '+f.origen.localizador+' · p. '+f.origen.inicio+
          ' · SHA-256 '+f.origen.sha256),crear('blockquote',f.origen.texto),
          aviso('Condiciones detectadas · '+(f.origen.condiciones.join(' / ')||'por revisar')),
          aviso('Excepciones detectadas · '+(f.origen.excepciones.join(' / ')||'por revisar')));
        d.append(detalle);
      }
      const div=crear('div',undefined,'campos');
      const checks=crear('div',undefined,'campos');
      const revisar=boton('Confirmar revisión para el ejercicio',()=>{
        if(!listo())return;
        r.revisada=true;editar();estadoRevision();
      },'linea');
      const rev=aviso('');
      function listo(){
        return [caso.marco,r.fuente,r.acto,f.version,f.fecha,f.fundamento].every(x=>typeof x==='string'&&x.trim())&&
          fechaISO(f.fecha)&&Number.isSafeInteger(r.rango)&&r.rango>0&&r.efecto&&r.requiere.length&&
          caso.reglas.every(otra=>otra===r||!otra.revisada||normalizarActo(otra.acto)!==normalizarActo(r.acto)||
            sesion.revisiones.get(otra.id)?.fecha===f.fecha)&&
          requisitos.every(([k])=>f[k]===true)&&perfil?.estado!=='invalido';
      }
      function estadoRevision(){
        revisar.disabled=r.revisada||!listo();
        rev.textContent=r.revisada?'Revisión declarada para este ejercicio. Las premisas siguen sujetas a contraste.':
          'Sin revisión. Completa el marco, la fuente, la fecha, el rango, el acto, un requisito y el fundamento. Comprueba los seis puntos.';
      }
      function cambio(){
        r.revisada=false;
        for(const [k] of requisitos)f[k]=false;
        for(const c of checks.querySelectorAll('input'))c.checked=false;
        d.querySelector('summary').textContent=r.id+' · '+(r.acto||'Regla pendiente');
        editar();estadoRevision();
      }
      const guardar=(obj,k)=>v=>{obj[k]=v;cambio()};
      div.append(campo('Fuente y localizador',r.fuente,guardar(r,'fuente'),{amplio:true,largo:true}),
        campo('Edición o versión',f.version,guardar(f,'version')),
        campo('Fecha de aplicación',f.fecha,guardar(f,'fecha'),{tipo:'date'}),
        campo('Rango en este marco',r.rango,guardar(r,'rango'),{tipo:'number'}),
        campo('Efecto',r.efecto,guardar(r,'efecto'),{opciones:opciones.efecto,vacio:'Seleccionar efecto'}),
        campo('Acto y sujeto comunes a las reglas en conflicto',r.acto,guardar(r,'acto'),{amplio:true}),
        grupo('Hechos requeridos',opcionesDe(caso.hechos),r.requiere,cambio),
        grupo('Excepciones que impiden aplicar',opcionesDe(caso.hechos),r.excepciones,cambio),
        grupo('Reglas superiores aplicables',opcionesDe(caso.reglas.filter(x=>x.id!==r.id)),r.superiores,cambio),
        campo('Fundamento de competencia, ámbito y prioridad',f.fundamento,guardar(f,'fundamento'),{largo:true,amplio:true}));
      for(const [k,t] of requisitos)checks.append(marcar(t,f[k],v=>{
        f[k]=v;r.revisada=false;editar();estadoRevision();
      }));
      d.append(div,checks,rev,revisar);
      if(!caso.reglas.some(x=>x.superiores.includes(r.id))){
        d.append(boton('Quitar norma',()=>{caso.reglas.splice(i,1);sesion.revisiones.delete(r.id);editar();pintar()},'texto'));
      }
      estadoRevision();cuerpo.append(d);
    }
    cuerpo.append(boton('Explorar consecuencias →',()=>ir('mapa'),'texto'));
  }
  function vistaMapa(cuerpo){
    if(perfil.estado==='invalido'||!perfil.nodos.length){
      cuerpo.append(aviso('Completa la información indicada arriba para construir el mapa.'),
        boton('Revisar hechos',()=>ir('hechos'),'linea'));
      return;
    }
    const cab=crear('div',undefined,'acciones');
    cab.append(crear('h3','Mapa de activación'),aviso(perfil.nodos.length+' nodos · '+perfil.aristas.length+' relaciones'));
    const graf=crear('div',undefined,'zona-grafo');graf.id='grafo';
    const detalle=crear('article',undefined,'detalle-nodo');detalle.id='seleccion';detalle.setAttribute('aria-live','polite');
    const leyenda=aviso('Selecciona una pieza, un hecho o una regla para seguir sus vínculos. Las líneas discontinuas indican pasos inactivos. El color coral señala una objeción o una excepción.');
    cuerpo.append(cab,leyenda,graf,detalle);
    const interior=crear('div',undefined,'interior-grafo');graf.append(interior);
    const ns='http://www.w3.org/2000/svg';
    const svg=document.createElementNS(ns,'svg');
    svg.setAttribute('aria-hidden','true');interior.append(svg);
    const posiciones=new Map(), botones=new Map(), nodos=new Map(perfil.nodos.map(x=>[x.id,x]));
    const relaciones=[];
    const disponible=perfil.nodos.filter(x=>x.tipo==='regla'||x.tipo==='hecho');
    function seleccionar(id,llevar=false){
      const n=nodos.get(id);
      if(!n)return;
      nodoElegido=id;
      const adyacentes=perfil.aristas.filter(e=>e.desde===id||e.hasta===id);
      const enlaces=new Set(adyacentes.flatMap(e=>[e.desde,e.hasta]));
      for(const [clave,b] of botones){
        b.setAttribute('aria-pressed',String(clave===id));
        b.classList.toggle('relacionado',enlaces.has(clave)&&clave!==id);
      }
      for(const [path,a] of relaciones)path.classList.toggle('resaltada',a.desde===id||a.hasta===id);
      detalle.replaceChildren(crear('div',nombres[n.tipo]+' · '+palabra(n.estado),'rotulo'),crear('h3',n.referencia));
      if(n.descripcion)detalle.append(crear('p',n.descripcion));
      if(n.documento)detalle.append(crear('p',n.documento+' · '+(n.pagina?'p. '+n.pagina:'falta la página')+' · '+n.sha256));
      if(n.fuente)detalle.append(crear('p',n.fuente));
      detalle.append(crear('p',palabra(n.explicacion)));
      if(n.motivo)detalle.append(crear('p',n.motivo));
      const ul=crear('ul',undefined,'conexiones');
      for(const e of adyacentes){
        const atras=e.hasta===id;
        const otra=atras?e.desde:e.hasta;
        const li=crear('li');
        const vinculo=boton((atras?'← ':'→ ')+(nodos.get(otra)?.referencia||otra),()=>seleccionar(otra,true),'texto');
        li.append(vinculo,crear('span',palabra(e.tipo)+' · '+palabra(e.explicacion)));
        ul.append(li);
      }
      detalle.append(ul);
      if(llevar){
        botones.get(id)?.focus({preventScroll:true});
        botones.get(id)?.scrollIntoView({block:'nearest',inline:'center'});
      }
    }
    const grupos=ids.map(t=>({tipo:t,ns:perfil.nodos.filter(n=>n.tipo===t)})).filter(g=>g.ns.length);
    const maximo=Math.max(...grupos.map(g=>g.ns.length),3);
    const altura=86*maximo+62,ancho=grupos.length*185+16;
    interior.style.width=ancho+'px';interior.style.height=altura+'px';
    svg.setAttribute('viewBox','0 0 '+ancho+' '+altura);
    for(const [i,g] of grupos.entries()){
      const x=14+i*185;
      const titulo=crear('span',nombres[g.tipo],'titulo-columna');
      titulo.style.left=x+'px';interior.append(titulo);
      for(const [j,n] of g.ns.entries()){
        const y=45+86*(j+(maximo-g.ns.length)/2);
        posiciones.set(n.id,{x,y:y+33});
        const b=boton('',()=>seleccionar(n.id),'nodo '+(n.activo?'activo':'inactivo'));
        b.dataset.nodo=n.id;
        b.style.left=x+'px';b.style.top=y+'px';
        const rotulo=n.tipo==='fuente'&&n.fuente?n.fuente:n.referencia;
        b.title=rotulo+' · '+palabra(n.estado);
        b.append(crear('b',rotulo),crear('small',palabra(n.estado)));
        interior.append(b);botones.set(n.id,b);
      }
    }
    for(const a of perfil.aristas){
      const x=posiciones.get(a.desde),y=posiciones.get(a.hasta);
      if(!x||!y)continue;
      const path=document.createElementNS(ns,'path');
      const origen=x.x+143;
      if(x.x===y.x){
        path.setAttribute('d','M '+origen+' '+x.y+' C '+(origen+40)+' '+x.y+' '+(origen+40)+' '+y.y+' '+origen+' '+y.y);
      }else{
        if(y.x-x.x>185){
          // Los hechos llegan a las reglas por el espacio entre las fuentes.
          const primera=posiciones.get('fuente:'+nodos.get(a.hasta).referencia);
          const centro=primera?.y??y.y;
          const carril=centro+(x.y>centro?43:-43)+(a.tipo==='excepcion'?3:-2);
          const separacion=a.tipo==='excepcion'?12:23;
          path.setAttribute('d','M '+origen+' '+x.y+' H '+(origen+separacion)+' V '+carril+
            ' H '+(y.x-separacion)+' V '+y.y+' H '+y.x);
        }else{
          path.setAttribute('d','M '+origen+' '+x.y+' C '+(origen+26)+' '+x.y+' '+(y.x-22)+' '+y.y+' '+y.x+' '+y.y);
        }
      }
      path.setAttribute('class',[a.activo?'activo':'inactivo',['oposicion','excepcion','refuta'].includes(a.tipo)?'objecion':''].join(' '));
      svg.append(path);relaciones.push([path,a]);
    }
    seleccionar(nodos.has(nodoElegido)?nodoElegido:(disponible.find(n=>n.tipo==='regla')||perfil.nodos[0]).id);
    if(ejercicio){
      const e=caso.pruebas.find(p=>p.id==='E5'), h=caso.hechos.find(h=>h.id==='H_ENTREGA');
      if(e&&h&&e.admision==='pendiente'&&representacion(caso)===representacion(ejercicioFechado())){
        const especial=crear('div',undefined,'entrega');
        especial.append(crear('h3','La entrega aún no está probada'),
          crear('p','Ensaya una valoración alternativa. Admite E5, da por comprobadas su autenticidad y contradicción, y declara probado el hecho de entrega en el ejercicio.'),
          boton('Ensayar la admisión de E5',()=>{
            Object.assign(e,{admision:'admitida',autentica:true,contradiccion:true});
            Object.assign(h,{valoracion:'probado',estandar:'Cotejo sintético de la constancia',
              motivo:'La pieza E5 sustenta la entrega tras la revisión hipotética de autenticidad y contradicción.'});
            nodoElegido='regla:N_ENTREGA';pintar();
          },'linea','aplicar-entrega'));
        cuerpo.append(especial);
      }
    }
    contrafactual(cuerpo);
    mostrarDerivacion(cuerpo,{crear,boton,campo,marcar,aviso,fila,descargar},sesion,
      ejercicio&&representacion(caso)===representacion(ejercicioFechado()));
    const dl=fila('Registro del razonamiento y sus límites');
    const ol=crear('ol');
    for(const h of perfil.evaluacion.hechos)ol.append(crear('li',h.id+' · '+palabra(h.estado)+'. '+h.explicacion));
    for(const r of perfil.evaluacion.reglas)ol.append(crear('li',r.id+' · '+palabra(r.estado)+'. '+r.explicacion));
    dl.append(ol,aviso('La explicación se genera de forma determinista a partir de las valoraciones. El expediente requiere revisión. El archivo Lean se comprueba por separado y solo cubre el par que selecciones.'));
    cuerpo.append(dl);
  }
  function contrafactual(cuerpo){
    const actos=perfil.nodos.filter(n=>n.tipo==='acto').map(n=>n.referencia);
    if(!actos.length)return;
    const panel=crear('section',undefined,'tarjeta cambio-minimo');
    panel.append(crear('div','Hipótesis · reglas fijas','rotulo'),crear('h3','¿Qué tendría que cambiar?'),
      crear('p','Elige los hechos cuya valoración contraria quieres ensayar. Cada cambio cuesta una unidad. No se modifican el expediente ni las pruebas.'));
    const validos=perfil.evaluacion.hechos.filter(h=>['probado','refutado'].includes(h.estado));
    const seleccion=new Set(validos.slice(0,8).map(h=>h.id));
    const resultado=crear('div');resultado.id='alternativas';resultado.setAttribute('role','status');
    const reset=()=>{resultado.replaceChildren();ultimaBusqueda=null};
    const control=campo('Consecuencias del acto',actos[0],reset,{id:'acto-objetivo',opciones:valores(actos)});
    panel.append(control);
    for(const h of validos){
      const alt=h.estado==='probado'?'refutado':'probado';
      panel.append(marcar(h.id+' · '+h.estado+' → '+alt,seleccion.has(h.id),v=>{
        if(v)seleccion.add(h.id);else seleccion.delete(h.id);
        reset();
      }));
    }
    const b=boton('Buscar cambios mínimos',()=>{
      reset();
      const hipotesis=validos.filter(v=>seleccion.has(v.id)).map(h=>({hecho:h.id,
        valor:h.estado==='probado'?'refutado':'probado',motivo:'Variación hipotética elegida para explorar la sensibilidad del resultado.'}));
      if(!hipotesis.length){resultado.textContent='Elige al menos una hipótesis.';return}
      if(hipotesis.length>12){resultado.textContent='Selecciona hasta 12 hechos para esta exploración en el navegador.';return}
      const limiteEvaluaciones=Math.max(1,Math.min(4096,Math.floor(160000/Math.max(1,perfil.nodos.length))));
      const r=contrafactualesMinimos(caso,{acto:$('acto-objetivo').value,hipotesis,limiteEvaluaciones});
      ultimaBusqueda=r;
      if(!r.exhaustivo||!['unico','multiples'].includes(r.estado)){
        resultado.textContent=r.estado==='agotado'?'Se agotó el límite sin certificar un mínimo. Acota las hipótesis.':
          r.estado==='no_posible'?'Con estas hipótesis no cambia el resultado.':r.diagnosticos.join(' ');
        return;
      }
      const ol=crear('ol');
      const efectos=s=>s.length?s.map(palabra).join(' y '):'sin consecuencia afirmada';
      resultado.append(crear('h4','Mínimo · '+r.minCambios+(r.minCambios===1?' cambio':' cambios')),
        crear('p','Resultado inicial · '+efectos(r.salidaOriginal)+' · '+r.evaluaciones+' combinaciones examinadas.'));
      for(const alt of r.alternativas){
        const li=crear('li');
        li.append(crear('span',alt.cambios.map(c=>c.hecho+' pasa a '+c.valor).join(', ')),
          crear('strong',' → '+efectos(alt.salida)));ol.append(li);
      }
      resultado.append(ol,aviso('El mínimo es relativo al acto, a las hipótesis elegidas y a este modelo. Perder una prohibición no basta para deducir un permiso.'));
    },'btn','ver-minimos');
    b.disabled=!validos.length;
    if(!validos.length)panel.append(aviso('Falta acreditar o refutar por lo menos un hecho.'));
    panel.append(b,resultado);cuerpo.append(panel);
  }
  function origenSeguro(f){
    if(!f||typeof f.texto!=='string'||typeof f.localizador!=='string'||
       !Number.isSafeInteger(f.inicio)||!Number.isSafeInteger(f.fin)||f.inicio<1||f.fin<f.inicio||
       typeof f.sha256!=='string'||!/^[a-f0-9]{64}$/i.test(f.sha256)||
       ![f.condiciones,f.excepciones].every(xs=>Array.isArray(xs)&&xs.every(v=>typeof v==='string')))return null;
    return {texto:f.texto,localizador:f.localizador,inicio:f.inicio,fin:f.fin,
      sha256:f.sha256,condiciones:f.condiciones,excepciones:f.excepciones};
  }
  function leer(datos){
    if(datos?.schema!=='lexleanrd.expediente/1'||datos.binding!==false||datos.proof_ref!==null||!datos.caso)
      throw Error('Se requiere un registro LexLeanRD de expediente.');
    const c=datos.caso;
    const razon='El registro tiene una estructura incompatible.';
    for(const [llave,max] of [['partes',200],['pruebas',1500],['hechos',500],['reglas',250]]){
      if(!Array.isArray(c[llave])||c[llave].length>max)throw Error('Revisa el tamaño y las listas del expediente.');
    }
    if(!c.partes.every(p=>typeof p==='string'&&p.trim())||!c.partes.length||
       typeof c.marco!=='string')throw Error(razon);
    for(const xs of [c.pruebas,c.hechos,c.reglas]){
      if(xs.some(x=>!x||typeof x.id!=='string'||!x.id.trim()||x.id.length>120)||
         new Set(xs.map(x=>x.id)).size!==xs.length)throw Error(razon);
    }
    const entorno=modelo();
    const esTexto=(x,ks)=>ks.every(k=>typeof x[k]==='string');
    const hechos=c.hechos.map(h=>{
      if(!esTexto(h,['descripcion','valoracion','estandar','motivo'])||!opciones.valoracion.some(([key])=>key===h.valoracion))throw Error(razon);
      return {id:h.id,descripcion:h.descripcion,valoracion:h.valoracion,estandar:h.estandar,motivo:h.motivo};
    });
    const pruebas=c.pruebas.map(p=>{
      if(!esTexto(p,['parte','documento','sha256','medio','hecho','signo','admision','regla'])||
        !c.partes.includes(p.parte)||!hechos.some(h=>h.id===p.hecho)||!p.sha256.match(/^[a-f0-9]{64}$/i)||
        typeof p.autentica!=='boolean'||typeof p.contradiccion!=='boolean'||
        p.pagina!==null&&(!Number.isSafeInteger(p.pagina)||p.pagina<=0))throw Error(razon);
      const tope=datos.paginas?.[p.id];
      if(Number.isSafeInteger(tope)&&tope>0){
        if(p.pagina>tope)throw Error('La página excede el archivo declarado.');
        entorno.paginas.set(p.id,tope);
      }
      const {id,parte,documento,sha256,pagina,medio,hecho,signo,admision,autentica,contradiccion,regla}=p;
      return {id,parte,documento,sha256,pagina,medio,hecho,signo,admision,autentica,contradiccion,regla};
    });
    const reglas=c.reglas.map(r=>{
      if(!esTexto(r,['fuente','efecto','acto'])||
         ![r.requiere,r.excepciones,r.superiores].every(xs=>Array.isArray(xs)&&xs.length<=500&&xs.every(x=>typeof x==='string'))||
         r.rango!==null&&(!Number.isSafeInteger(r.rango)||r.rango<1))throw Error(razon);
      const f=datos.revisiones?.[r.id],limpia=fichaNueva();
      if(f&&typeof f==='object'){
        for(const k of ['fundamento','fecha','version'])if(typeof f[k]==='string')limpia[k]=f[k];
        if(f.fecha!==undefined&&f.fecha!==''&&!fechaISO(f.fecha))
          throw Error('Fecha inválida en la revisión de '+r.id+'. Usa una fecha de calendario en formato AAAA-MM-DD.');
        if(r.fechaAplicacion!==undefined&&r.fechaAplicacion!==limpia.fecha)
          throw Error('La fecha de la regla '+r.id+' no coincide con la de su revisión.');
        limpia.origen=origenSeguro(f.origen);
      }
      entorno.revisiones.set(r.id,limpia);
      const {id,fuente,rango,requiere,excepciones,efecto,acto,superiores}=r;
      return {id,fuente,rango,requiere,excepciones,efecto,acto,superiores,revisada:false};
    });
    entorno.caso={marco:c.marco,partes:c.partes,pruebas,hechos,reglas};
    return entorno;
  }

  $('nuevo-caso').onclick=()=>{if(permiso())abrir(modelo(),'hechos')};
  $('caso-ejemplo').onclick=()=>{
    if(!permiso())return;
    const m=modelo();m.caso=ejercicioFechado();
    for(const r of m.caso.reglas){
      m.revisiones.set(r.id,{...fichaNueva(),fecha:r.fechaAplicacion,version:'Ejemplo 1',fundamento:'Premisas declaradas del ejercicio didáctico.',
        ...Object.fromEntries(requisitos.map(([k])=>[k,true]))});
    }
    abrir(m,'mapa',true);
    $('resumen-caso').scrollIntoView({block:'start'});
  };
  $('importar').onclick=()=>$('registro').click();
  $('registro').onchange=async()=>{
    const f=$('registro').files[0],ahora=turno;
    $('registro').value='';
    if(!f)return;
    try{
      if(f.size>10*1024*1024)throw Error('Selecciona un JSON de hasta 10 MB.');
      const nuevo=leer(JSON.parse(await f.text()));
      if(ahora!==turno||!permiso())return;
      abrir(nuevo,'reglas');
      mensaje('Registro local abierto. Se omiten las salidas guardadas y se exige una nueva revisión de las reglas. Vuelve a cotejar las piezas con los PDF originales.');
    }catch(e){
      if(ahora===turno)mensaje((e instanceof SyntaxError?'JSON ilegible.':e.message)+' El expediente anterior se conserva.');
    }
  };
  return {
    borrador(s){
      if(subiendo){mensaje('Termina la carga de piezas antes de trasladar un pasaje.');return false}
      if(zona.hidden)abrir(modelo(),'reglas');
      if(ejercicio){
        if(!permiso())return false;
        abrir(modelo(),'reglas');
      }
      const r=nuevaRegla();
      const f=s.borrador.fuente;
      const existente=caso.reglas.find(x=>{
        const o=sesion.revisiones.get(x.id)?.origen;
        return o&&o.sha256===f.sha256&&o.localizador===f.localizador&&o.inicio===f.inicio&&o.texto===s.fragment.texto;
      });
      if(existente){tab='reglas';pintar();mensaje('El pasaje ya figura en la regla '+existente.id+'.');return true}
      r.fuente=s.fragment.norma+' · '+f.localizador+' · pág. '+f.inicio;
      r.efecto=efectoPropuesto(s.recibo,s.borrador.signo);
      sesion.revisiones.set(r.id,{...fichaNueva(),origen:origenSeguro({...f,texto:s.fragment.texto,
        condiciones:s.propuesta.condiciones,excepciones:s.propuesta.excepciones})});
      caso.reglas.push(r);tab='reglas';cambios=true;mensaje();pintar();return true;
    }
  };
}
