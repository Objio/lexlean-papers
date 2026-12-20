import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {casoEjemplo} from '../docs/casos.mjs';
import {compilarDerivacion, solicitudEjemplo} from '../docs/derivacion.mjs';

const base=()=>readFile(new URL('../docs/base-lean.txt',import.meta.url),'utf8');
const prueba=async (s=solicitudEjemplo())=>compilarDerivacion(s,await base());

test('dos reglas con un requisito compartido producen cuatro escenarios y dos mínimos distintos',async()=>{
  const s=solicitudEjemplo();
  const copia=structuredClone(s);
  const r=await prueba(s);
  assert.deepEqual(s,copia);
  assert.equal(r.estado,'preparada');
  assert.equal(r.verificada,false);
  assert.equal(r.vinculante,false);
  assert.equal(r.resultado,'negada');
  assert.deepEqual(r.hechos.map(x=>x.id),['H_AVISO','H_EXCEPCION']);
  assert.equal(r.tabla.length,4);
  assert.equal(r.minimo,1);
  assert.deepEqual(r.alternativas.map(x=>[x.cambios,x.resultado]),[
    [['H_AVISO'],'sinDato'],[['H_EXCEPCION'],'afirmada'],
  ]);
  assert.ok(r.prosa.includes('N_SUP')&&r.prosa.includes('N_INF')&&r.prosa.includes('H_AVISO'));
  assert.match(r.lean,/theorem resultadoInicial/);
  assert.match(r.lean,/theorem tablaCompleta/);
  assert.match(r.lean,/theorem todosLosMinimos/);
  assert.match(r.lean,/confrontar /);
  assert.equal(r.lean,(await prueba(copia)).lean);
});

test('la tabla nunca convierte una oposición sin prioridad en permiso ni en prohibición',async()=>{
  const s=solicitudEjemplo();
  s.caso.reglas[1].superiores=[];
  s.vinculo=null;
  const r=await prueba(s);
  assert.equal(r.resultado,'conflicto');
  assert.equal(r.tabla[1].resultado,'sinDato');
  assert.equal(r.minimo,1);
  assert.deepEqual(r.alternativas.map(x=>x.cambios),[['H_EXCEPCION']]);
  assert.match(r.prosa,/conflicto/i);
});

test('deniega cambios de identidad, fecha, habilitación y autoridad no acreditada en ambas direcciones',async()=>{
  const alteraciones=[
    s=>{s.claves.N_SUP.sujeto='otra persona'},
    s=>{s.claves.N_INF.jurisdiccion=' '},
    s=>{s.claves.N_SUP.version='distinta'},
    s=>{s.claves.N_INF.momento='2024-02-30'},
    s=>{s.claves.N_INF.proposicion='otro objeto'},
    s=>{s.claves.N_INF.acto='acto distinto'},
    s=>{s.revisiones.N_SUP.fecha='2024-02-30'},
    s=>{s.revisiones.N_SUP.competencia=false},
    s=>{s.revisiones.N_INF.alcance=false},
    s=>{s.revisiones.N_INF.vigencia='sí'},
    s=>{s.caso.reglas[0].revisada=false},
    s=>{s.vinculo.inversa='sinDato'},
    s=>{s.vinculo.directa='afirmada'},
    s=>{s.vinculo.clave.sujeto='otro'},
    s=>{s.vinculo.fundamento.pagina=0},
    s=>{s.vinculo.fundamento.documento=''},
    s=>{s.vinculo.primera=s.vinculo.segunda},
    s=>{s.vinculo.revisado=false},
    s=>{s.vinculo=null},
    s=>{s.caso.reglas[1].superiores=[]},
    s=>{s.caso.reglas[1].efecto='obliga'},
    s=>{s.caso.hechos[0].valoracion='controvertido'},
    s=>{s.caso.pruebas[3].admision='pendiente'},
    s=>{s.caso.hechos[0].motivo='sin referencias a los apoyos'},
    s=>{s.caso.reglas.push({...s.caso.reglas[0],id:'N_TERCERA'})},
    s=>{s.caso.reglas[0].excepciones.push('H_ENTREGA')},
    s=>{s.caso.hechos[0].valoracion='refutado';s.caso.hechos[1].valoracion='controvertido'},
    s=>{s.caso.reglas[1].requiere=[]},
    s=>{s.oposicionConfirmada=false},
  ];
  for(const [i,alterar] of alteraciones.entries()){
    const s=solicitudEjemplo();alterar(s);
    const r=await prueba(s);
    assert.equal(r.estado,'abstencion',String(i));
    assert.equal(r.lean,null);
    assert.equal(r.verificada,false);
    assert.ok(r.razon.length>10);
  }
});

test('la modificación de campos del expediente después de iniciar el cálculo no altera el código',async()=>{
  const s=solicitudEjemplo(), limpio=structuredClone(s),b=await base();
  const pendiente=compilarDerivacion(s,b);
  s.caso.hechos[0].valoracion='pendiente';
  s.vinculo.directa='afirmada';
  const r=await pendiente;
  assert.equal(r.lean,(await compilarDerivacion(limpio,b)).lean);
  assert.deepEqual(r.entrada,limpio);
});

test('la prosa libre, la identidad y los nombres de fichero quedan fuera de Lean',async()=>{
  const s=solicitudEjemplo();
  const previo=await prueba(s);
  const marca='dato_del_taller_2026';
  s.caso.marco+=' '+marca;
  s.caso.pruebas[0].documento=marca+'.pdf';
  s.vinculo.fundamento.documento=marca;
  const r=await prueba(s);
  assert.equal(r.estado,'preparada');
  assert.ok(!r.lean.includes(marca));
  assert.ok(!r.lean.includes('H_AVISO'));
  assert.notEqual(r.huella,previo.huella);
  assert.match(r.huella,/^[a-f0-9]{64}$/);
  const incompatible=await compilarDerivacion(s,(await base())+'\n-- otra revisión');
  assert.equal(incompatible.estado,'abstencion');
  assert.equal(incompatible.lean,null);
  assert.deepEqual(s.caso.hechos,casoEjemplo().hechos);
});

test('un solo efecto puede requerir dos cambios, y el límite se aplica antes de enumerar',async()=>{
  const s=solicitudEjemplo();
  s.caso.reglas[1].requiere=['H_EXCEPCION'];
  s.caso.reglas[0].excepciones=[];
  s.caso.hechos[0].valoracion='refutado';
  s.caso.hechos[0].motivo='E2 prevalece en este escenario sobre E1 y E3.';
  s.caso.reglas[1].requiere=['H_AVISO','H_EXCEPCION'];
  s.caso.reglas[0].requiere=['H_AVISO','H_EXCEPCION'];
  const r=await prueba(s);
  assert.equal(r.minimo,2);
  assert.equal(r.resultado,'sinDato');
  assert.deepEqual(r.alternativas.map(x=>x.cambios),[['H_AVISO','H_EXCEPCION']]);
  for(let i=0;i<3;i++){
    const id='H_X'+i;
    s.caso.hechos.push({...s.caso.hechos[1],id});
    s.caso.pruebas.push({...s.caso.pruebas[3],id:'Ex'+i,hecho:id});
    s.caso.reglas[1].requiere.push(id);
  }
  const limite=await prueba(s);
  assert.equal(limite.estado,'abstencion');assert.match(limite.razon,/cuatro|4/i);
});

test('dos reglas que siempre chocan juntas pueden carecer de cambios de efecto',async()=>{
  const s=solicitudEjemplo();
  s.caso.reglas[0].excepciones=[];
  s.caso.reglas[1].superiores=[];
  s.vinculo=null;
  const r=await prueba(s);
  assert.equal(r.estado,'preparada');
  assert.equal(r.minimo,null);
  assert.deepEqual(r.alternativas,[]);
  assert.match(r.lean,/theorem ningunCambio/);
  assert.deepEqual(r.tabla.map(x=>x.resultado),['conflicto','sinDato']);
});

test('cada resultado objetivo recibe su propio mínimo, incluidos los cambios de diagnóstico',async()=>{
  const s=solicitudEjemplo();
  s.caso.reglas[1].superiores=[];
  s.vinculo=null;
  const r=await prueba(s);
  assert.equal(r.objetivos.sinDato.minimo,1);
  assert.equal(r.objetivos.afirmada.minimo,1);
  assert.equal(r.objetivos.negada.minimo,null);
  assert.equal(r.objetivos.conflicto.minimo,0);
  assert.match(r.lean,/theorem fronteraExacta/);
  assert.match(r.lean,/theorem objetivosImposibles/);
  assert.deepEqual(r.objetivos.sinDato.alternativas.map(x=>x.cambios),[['H_AVISO']]);
});

test('permite prioridad inversa verificada y cuatro hechos en ambas listas, sin duplicarlos',async()=>{
  const s=solicitudEjemplo();
  const [prohibicion,permiso]=s.caso.reglas;
  permiso.superiores=[];
  prohibicion.superiores=['N_INF'];
  permiso.rango=1;prohibicion.rango=2;
  s.vinculo.directa='afirmada';s.vinculo.inversa='negada';
  for(let i=0;i<2;i++){
    const id='H_X'+i;
    s.caso.hechos.push({...s.caso.hechos[1],id,motivo:'Se adopta Ex'+i+'.'});
    s.caso.pruebas.push({...s.caso.pruebas[3],id:'Ex'+i,hecho:id});
    permiso.excepciones.push(id);
    prohibicion.excepciones.push(id);
  }
  const r=await prueba(s);
  assert.equal(r.estado,'preparada');
  assert.equal(r.resultado,'afirmada');
  assert.equal(r.tabla.length,16);
  assert.equal(r.minimo,1);
  assert.equal(r.alternativas.length,3);
});

test('no recorta una cadena de prioridad ni admite datos ajenos al contrato',async()=>{
  for(const alterar of [
    s=>{s.caso.reglas[0].rango=2;s.caso.reglas[1].rango=3;s.caso.reglas[2].rango=1;s.caso.reglas[0].superiores=['N_ENTREGA']},
    s=>{s.vinculo.fundamento.pagina=2.5},
    s=>{s.vinculo.fundamento.pagina=Number.MAX_VALUE},
    s=>{s.claves.N_INF.otra='condición'},
    s=>{s.caso.reglas[1].fechaAplicacion='2025-05-15'},
    s=>{s.schema='otro'},
    s=>{s.lean='Código externo'},
    s=>{s.claves.N_SUP.momento=s.claves.N_INF.momento=s.vinculo.clave.momento='2024-07-01'},
  ]){
    const s=solicitudEjemplo();alterar(s);
    assert.equal((await prueba(s)).estado,'abstencion');
  }
});

test('la explicación distingue activación, desplazamiento y excepción, conservando las hipótesis',async()=>{
  const r=await prueba();
  assert.deepEqual(r.tabla.map(f=>f.reglas.map(x=>[x.id,x.estado])),[
    [['N_INF','desplazada'],['N_SUP','aplicable_condicional']],
    [['N_INF','no_aplica'],['N_SUP','no_aplica']],
    [['N_INF','aplicable_condicional'],['N_SUP','exceptuada']],
    [['N_INF','no_aplica'],['N_SUP','exceptuada']],
  ]);
  assert.deepEqual(r.tabla[2].valoraciones,[{id:'H_AVISO',estado:'probado'},{id:'H_EXCEPCION',estado:'probado'}]);
  assert.deepEqual(r.hechos.map(h=>h.estado),['probado','refutado']);
  assert.ok(r.prosa.includes('H_EXCEPCION')&&!r.prosa.includes('desplazada si se acredita'));
});

test('la entrada exige marco, motivos de revisión y condiciones expresas del par',async()=>{
  const s=solicitudEjemplo();
  for(const alterar of [
    t=>{t.caso.marco='   '}, t=>{t.revisiones.N_SUP.fundamento=''},
    t=>{t.claves.N_SUP.acto=' '},t=>{t.caso.reglas[0].excepciones.push('H_AVISO')},
  ]){
    const t=structuredClone(s);alterar(t);
    assert.equal((await prueba(t)).estado,'abstencion');
  }
});

test('oráculo booleano independiente para dos y tres hechos, tres prioridades y toda inversión',async()=>{
  const plantilla=await base();
  let total=0,filas=0;
  for(const n of [2,3]){
    const ids=['H_AVISO','H_EXCEPCION','H_X'].slice(0,n);
    const inicial=[true,false,false].slice(0,n);
    const opciones=[];
    // Cada hecho puede ser requisito (+1), excepción (-1) o ajeno (0) a cada regla.
    for(let k=0;k<3**n;k++){
      const r=ids.map((_,i)=>(Math.floor(k/3**i)%3)-1);
      if(r.includes(1))opciones.push(r);
    }
    const campos=p=>({requiere:ids.filter((_,i)=>p[i]===1),excepciones:ids.filter((_,i)=>p[i]===-1)});
    for(const a of opciones)for(const b of opciones){
      if(ids.some((_,i)=>!a[i]&&!b[i]))continue;
      for(const orden of [-1,0,1]){
        const s=solicitudEjemplo(),[proh,perm]=s.caso.reglas;
        if(n===3){
          s.caso.hechos.push({...s.caso.hechos[1],id:'H_X',motivo:'Se acoge E6.'});
          s.caso.pruebas.push({...s.caso.pruebas[3],id:'E6',hecho:'H_X'});
        }
        Object.assign(perm,campos(a));Object.assign(proh,campos(b));
        if(orden===0){perm.superiores=[];s.vinculo=null}
        if(orden===1){
          Object.assign(perm,{superiores:[],rango:1});Object.assign(proh,{superiores:[perm.id],rango:2});
          Object.assign(s.vinculo,{directa:'afirmada',inversa:'negada'});
        }
        const r=await compilarDerivacion(s,plantilla);
        assert.equal(r.estado,'preparada',r.razon);
        assert.equal(r.tabla.length,2**n);
        const cota={afirmada:null,negada:null,sinDato:null,conflicto:null};
        for(let m=0;m<2**n;m++){
          const valores=inicial.map((x,i)=>Boolean(m&(1<<i))?!x:x);
          const activa=p=>p.every((signo,i)=>signo===0||valores[i]===(signo===1));
          const afirma=activa(a),niega=activa(b);
          const fin=afirma&&niega?['negada','conflicto','afirmada'][orden+1]:
            afirma?'afirmada':niega?'negada':'sinDato';
          assert.equal(r.tabla[m].resultado,fin);
          assert.deepEqual(r.tabla[m].cambios,ids.filter((_,i)=>valores[i]!==inicial[i]));
          const coste=valores.filter((x,i)=>x!==inicial[i]).length;
          if(cota[fin]===null||cota[fin]>coste)cota[fin]=coste;
          filas++;
        }
        for(const x of Object.keys(cota))assert.equal(r.objetivos[x].minimo,cota[x]);
        total++;
      }
    }
  }
  assert.equal(total,936);
  assert.equal(filas,7212);
});

test('la prueba particular coteja activación previa y prioridad incluso si el resultado coincide',async()=>{
  const r=await prueba();
  assert.match(r.lean,/theorem tablaActivacion/);
  assert.match(r.lean,/theorem prioridadDelPar/);
  assert.match(r.lean,/def reglasDelCaso/);
  assert.match(r.lean,/preferencia par.fst par.snd vinculo/);
});
