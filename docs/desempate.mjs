/** Distingue la información del observador y los votos del perfil de referencia. */
const planVoto='109eb138d73beb496d5f195073076575ef1c413f5b1023583e7f59714193ded7';
const reglasVoto=['umbral','amplio','restringido'];
const predicados=(convocatoria,presentes,si,presidencia)=>{
  const quor=presentes>=(convocatoria===1?8:6);
  const deshace=presidencia&&si*2===presentes;
  return {
    umbral:quor&&si>=5,
    amplio:quor&&(si>=5||deshace),
    restringido:quor&&(si>=5||(deshace&&presentes===8)),
  };
};
export function escena(convocatoria,presentes,presidencia){
  if(![1,2].includes(convocatoria)||![6,8].includes(presentes)||typeof presidencia!=='boolean')
    throw Error('El ejercicio requiere un empate con seis u ocho presentes');
  const si=presentes/2;
  const votos=Array.from({length:8},(_,i)=>i>=presentes?'ausente':i<si?'si':'no');
  if(!presidencia)[votos[0],votos[si]]=[votos[si],votos[0]];
  return {votos,totales:{presentes,si,no:si,ausentes:8-presentes},
    ...predicados(convocatoria,presentes,si,presidencia)};
}
const fact=n=>n<2?1:n*fact(n-1);

// Las clases homogéneas admiten una acción perfecta. En una clase mixta,
// decidir por la mayoría minimiza errores entre acciones sin abstención.
export function medirCoste(predicado,completa){
  if(!reglasVoto.includes(predicado)||typeof completa!=='boolean')throw Error('Modelo fuera del plan');
  const grupos=new Map();
  let perfiles=0;
  for(const c of [1,2])for(let p=1;p<=8;p++)for(let si=0;si<=p;si++){
    for(const pres of [false,true]){
      const a=si-Number(pres),n=p-si-Number(!pres),e=8-p;
      if(a<0||n<0)continue;
      const peso=fact(7)/(fact(a)*fact(n)*fact(e));
      perfiles+=peso;
      const observacion=completa?[c,p,si,pres]:[c,p,si];
      const k=JSON.stringify(observacion);
      if(!grupos.has(k))grupos.set(k,{observacion,negativos:0,positivos:0});
      grupos.get(k)[predicados(c,p,si,pres)[predicado]?'positivos':'negativos']+=peso;
    }
  }
  const mixtas=[...grupos.values()].filter(g=>g.negativos&&g.positivos);
  let ab=[[0,0]];
  for(const m of mixtas){
    ab=ab.flatMap(([a,e])=>[[a+m.negativos+m.positivos,e],[a,e+Math.min(m.positivos,m.negativos)]]);
  }
  ab.sort(([a,e],[b,f])=>a-b||e-f);
  const frontera=ab.filter(([,e],i)=>ab.slice(0,i).every(([,f])=>e<f));
  return {predicado,completa,perfiles,observaciones:grupos.size,mixtas,frontera};
}

function realiza(punto,grupos){
  const decisiones=punto.acciones_mixtas;
  if(!Array.isArray(decisiones)||decisiones.length!==grupos.length)return false;
  let a=0,e=0;
  // Solo los grupos mixtos tienen acciones pendientes. En los demás se toma la común.
  for(const [i,g] of grupos.entries()){
    switch(decisiones[i]){
      case 'admitir':e+=g.negativos;break;
      case 'rechazar':e+=g.positivos;break;
      case 'abstenerse':a+=g.negativos+g.positivos;break;
      default:return false;
    }
  }
  return a===punto.abstenciones&&e===punto.errores;
}

export function contrastarDesempate(datos){
  if(datos.protocolo!=='lexleanrd.desempate/1'||datos.plan_sha256!==planVoto||
     datos.decisor!=="Una acción determinista por observación"||
     datos.unidad!=="Perfil sintético"||
     datos.peso!=="Una unidad por asignación individual y convocatoria"||
     datos.testigo!=="En grupos puros se elige el resultado común. En los mixtos se usa la acción indicada."||
     !Array.isArray(datos.experimentos)||datos.experimentos.length!==6)throw Error('Protocolo distinto');
  const salida=[];
  for(const regla of reglasVoto)for(const completa of [false,true]){
    const halladas=datos.experimentos.filter(
      f=>f.predicado===regla&&f.voto_presidencial_observado===completa);
    if(halladas.length!==1)throw Error('Falta una observación única');
    const e=halladas[0];
    const r=medirCoste(regla,completa);
    if(r.perfiles!==e.perfiles||r.observaciones!==e.observaciones||
       !Array.isArray(e.mixtas)||!Array.isArray(e.frontera)||r.mixtas.length!==e.mixtas.length||
       !e.frontera.every(punto=>realiza(punto,r.mixtas))||
       r.mixtas.some((g,i)=>g.positivos!==e.mixtas[i].positivos||g.negativos!==e.mixtas[i].negativos||
            JSON.stringify(g.observacion)!==JSON.stringify(e.mixtas[i].observacion))||
       JSON.stringify(r.frontera)!==JSON.stringify(e.frontera.map(v=>[v.abstenciones,v.errores]))||
       Math.min(...r.frontera.map(([a,err])=>a+2*err))!==e.minimo_doble_error_mas_abstenciones)
      throw Error('Resultados distintos a los del registro');
    salida.push(r);
  }
  return salida;
}

export function iniciarDesempate({$,crear,texto},registro){
  const mostrar=$('mostrar-presidencia'),cambiar=$('intercambiar-voto');
  const modelo=$('regla-consejo'),empate=$('empate-consejo'),turno=$('convocatoria-consejo');
  const controles=[mostrar,cambiar,modelo,empate,turno];
  let pres=true,carga,datos;
  function dibujar(){
    const completa=mostrar.checked, p=Number(empate.value),c=Number(turno.value);
    const regla=modelo.value;
    const ensayo=datos.find(d=>d.predicado===regla&&d.completa===completa);
    const a=escena(c,p,completa?pres:true),b=escena(c,p,false);
    const desconocido=!completa&&a[regla]!==b[regla];
    cambiar.disabled=!completa;
    const caja=$('votos-consejo');
    caja.replaceChildren();
    for(const [i,v] of a.votos.entries()){
      const plaza=crear('li');
      plaza.dataset.voto=v;
      const titulo=completa?(i===0?'Preside':'Vocal '+i):'';
      const opcion={si:'Sí',no:'No',ausente:'Ausente'}[v];
      plaza.append(crear('b',opcion));
      if(titulo)plaza.append(crear('span',titulo));
      if(i===0&&completa)plaza.classList.add('preside');
      caja.append(plaza);
    }
    texto('totales-consejo',p+' presentes · '+a.totales.si+' a favor · '+a.totales.no+' en contra');
    texto('fallo-consejo',desconocido?'Abstenerse':a[regla]?'Admitir':'Rechazar');
    texto('motivo-consejo',desconocido?
      'Con estos totales caben dos decisiones. Falta saber cómo votó quien preside.':
      p===6&&c===1?'La primera convocatoria requiere ocho presentes. El sentido del voto no subsana el quórum.':
      regla==='umbral'?'La regla exige cinco votos favorables incluso si hay empate.':
      regla==='restringido'&&p<8?'Esta lectura limita el desempate a la participación de los ocho miembros.':
      pres?'El voto presidencial favorable permite el desempate según este supuesto.':
      'El voto presidencial es negativo. El total de votos a favor tampoco alcanza cinco.');
    const puntos=ensayo.frontera;
    const errores=puntos[0][1], abstenciones=puntos[puntos.length-1][0];
    texto('coste-resumen',errores?
      'Si responde siempre, el mínimo es '+errores+' errores. Para responder sin errores debe abstenerse en al menos '+abstenciones+' perfiles.':
      'Los datos visibles bastan para reproducir este predicado en los 8.748 perfiles, sin errores ni abstenciones.');
    texto('coste-observacion',ensayo.observaciones+' observaciones distintas · '+ensayo.mixtas.length+
      (ensayo.mixtas.length===1?' ambigua':' ambiguas'));
    const cuerpo=$('coste-puntos').tBodies[0];
    cuerpo.replaceChildren();
    for(const [a,e] of puntos){
      const tr=crear('tr');
      tr.dataset.punto=String(a);
      tr.append(crear('td',String(a)),crear('td',String(e)),crear('td',String(ensayo.perfiles-a)));
      cuerpo.append(tr);
    }
  }
  return async ()=>{
    try{
      carga??=registro();
      if(!datos){
        datos=contrastarDesempate(await carga);
        for(const e of controles){e.disabled=false;e.oninput=dibujar}
        mostrar.oninput=()=>{pres=true;dibujar()};
        cambiar.onclick=()=>{if(mostrar.checked){pres=!pres;dibujar()}};
        $('contenido-consejo').hidden=false;
        $('error-consejo').hidden=true;
        dibujar();
      }
    }catch{
      $('contenido-consejo').hidden=true;
      $('error-consejo').hidden=false;
      texto('error-consejo','El nuevo cálculo y los datos de referencia no se pudieron cotejar. Consulta el protocolo de esta edición.');
    }
  };
}
