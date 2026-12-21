import test from 'node:test';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFile } from 'node:fs/promises';
import { PERFILES } from '../docs/anclas.mjs';
import { evaluar, revisar, construirLean, describir, resumen, cambiosMinimos } from '../docs/revision.mjs';

const fragment = {
  norma: 'CONSTITUCION-2024',
  localizador: '69.10',
  texto: '10) Las normas del debido proceso se aplicarán a toda clase de actuaciones judiciales y administrativas.',
};
const hecho='actuacion_judicial_o_administrativa';
const documento={sha256:'bbaaf90ebad6bf2dfb23aa64fb8562bcd92460a7ddb2101a2da5edc310813b6b', pagina:1, id:'S2'};
const completo={sha256:'0f4da013601cbb9dda0cd6ec7695611180ec0d1af51550041ed67875f56dcaa3', pagina:24, id:'S213'};
const solicitud=(facts={},archivo=documento)=>({documento:archivo,fragment,facts});
const huella=t=>createHash('sha256').update(t).digest('hex');
const perfil='69.10';

test('dos pasajes, un mismo programa, dos artículos distintos',()=>{
  const a=evaluar(perfil,{[hecho]:true}), b=evaluar('112',{materia_organica:true});
  assert.equal(a.goals,b.goals);
  assert.equal(a.model_result,'supported');
  assert.notDeepEqual(a.trace,b.trace);
  assert.equal(a.goals.match(/example : /g).length,3);
  assert.match(a.goals,/¬ eligible/);
  assert.doesNotMatch(a.goals,/materia_|actuacion_|69\.10|112/);
});

test('omitir y declarar incertidumbre cambian el rastro, con la misma salida',async()=>{
  const a=await revisar(solicitud()), b=await revisar(solicitud({[hecho]:null}));
  const c=await revisar(solicitud({[hecho]:false})), d=await revisar(solicitud({[hecho]:true}));
  assert.deepEqual([a,b,c,d].map(r=>r.model_result),['open','open','blocked','supported']);
  assert.equal(a.goals_sha256,b.goals_sha256);
  assert.notEqual(a.review_id,b.review_id);
  assert.deepEqual([a,b,c,d].map(r=>r.trace[0].state),['absent','unknown','blocks','satisfied']);
  assert.equal(new Set([a,b,c,d].map(r=>r.origin_id)).size,4);
  for(const r of [a,b,c,d]){
    assert.equal(r.binding,false);
    assert.equal(r.admitted,false);
    assert.equal(r.decision,'abstain');
    assert.equal(r.proof_ref,null);
    assert.deepEqual(Object.values(r.gates),Array(6).fill('unknown'));
    assert.equal(r.locator.page,24);
    assert.equal(r.request.documento.pagina,1);
    assert.equal(r.trace[0].revision_id,r.revision_id);
    assert.equal(r.lean_status,'goal_only');
    assert.equal(r.goals_sha256,huella(r.goals));
    assert.match(describir(r.trace[0]),/actuación judicial o administrativa/i);
    assert.ok(resumen(r).length>5);
  }
});

test('extracto y PDF íntegro comparten una entrada del compilador, no identidad documental',async()=>{
  const a=await revisar(solicitud()),b=await revisar(solicitud({},completo));
  assert.equal(a.compile_run_id,b.compile_run_id);
  assert.equal(a.review_id,b.review_id);
  assert.equal(a.goals_sha256,b.goals_sha256);
  assert.notEqual(a.origin_id,b.origin_id);
  assert.equal(b.request.documento.pagina,b.locator.page);
  assert.deepEqual(a.request,solicitud());
});

test('en 138.2 la excepción invierte el signo y una falta bloquea aunque quede una duda',()=>{
  const sim=(a,b,c)=>evaluar('138.2',{persona_interesada:a,procedimiento_para_acto_administrativo:b,excepcion_legal_aplicable:c});
  assert.deepEqual([true,false,null].map(c=>sim(true,true,c).model_result),['blocked','supported','open']);
  assert.equal(sim(false,true,null).model_result,'blocked');
  assert.equal(sim(true,true,true).trace[2].state,'blocks');
  assert.match(sim(true,true,true).goals,/\.neg \(\.atom 0\)/);
  assert.match(sim(true,true,true).goals,/\.read 1, \.read 2, \.conj, \.read 0, \.flip, \.conj/);
});

test('los datos y el perfil se fijan antes de ceder control. Ningún texto libre a Lean',async()=>{
  for(const f of [null,[true],{[hecho]:0},{[hecho]:'yes'},{[hecho]:undefined},{otra:true},
    JSON.parse('{"__proto__":true}'),Object.create({otra:true}),{get [hecho](){return true;}}]){
    assert.throws(()=>evaluar(perfil,f));
    await assert.rejects(revisar(solicitud(f)));
  }
  for (const x of ['constructor','__proto__','260',112,'69.10\n#eval 0'])assert.throws(()=>evaluar(x,{}));
  for (const s of [{...solicitud(),decision:'yes'},{...solicitud(),fragment:{...fragment,texto:fragment.texto+' '}},
      {...solicitud(),fragment:{...fragment,texto:'falso'}},solicitud({},{...documento,pagina:24}),
      solicitud({},{...documento,otro:1}),solicitud({},{...completo,id:'S2'}),
      solicitud({},{...documento,sha256:'f'.repeat(64)})]) await assert.rejects(revisar(s));
  const s=structuredClone(solicitud());
  const pendiente=revisar(s);
  s.facts[hecho]=true;
  s.documento.id='S1';
  s.fragment.texto='alterado';
  assert.deepEqual((await pendiente).request,solicitud());
});

test('regeneración con base Lean fijada y rechazo de cualquier recibo sustituido',async()=>{
  const r=await revisar(solicitud({[hecho]:true}));
  const doc=await readFile(new URL('../docs/base-revision.txt',import.meta.url),'utf8');
  assert.equal(doc,await readFile(new URL('../formal/ReviewIR.lean',import.meta.url),'utf8'));
  const reg=await readFile(new URL('../docs/base-registro.txt',import.meta.url),'utf8');
  assert.equal(reg,await readFile(new URL('../formal/Registro.lean',import.meta.url),'utf8'));
  const salida=await construirLean(r,doc,reg);
  assert.equal(salida.match(/^example : /gm).length,5);
  assert.ok(salida.includes(r.revision_id)&&salida.includes(documento.sha256));
  assert.ok(salida.includes('reabrir evidencia = some declaracion'));
  assert.ok(salida.includes('entorno evidencia'));
  assert.ok(salida.includes('comprimir')&&salida.includes('(.atom 0)'));
  assert.equal(r.registro_sha256,huella(reg));
  assert.equal(r.resguardo_sha256,huella(r.resguardo));
  await assert.rejects(construirLean(r,doc,reg+' '));
  const d=await revisar(solicitud()),n=await revisar(solicitud({[hecho]:null}));
  assert.equal(d.goals,n.goals);
  assert.notEqual(d.resguardo,n.resguardo);
  assert.ok(d.resguardo.includes('.omitido')&&n.resguardo.includes('.dudoso'));
  assert.ok(salida.includes(r.goals));
  assert.ok(salida.includes(r.origin_id));
  assert.ok(!salida.includes(fragment.texto));
  await assert.rejects(construirLean(r,doc+'\n',reg));
  for(const mutation of [{origin_id:'f'.repeat(64)},{gates:{}},{proof_ref:'aprobado'},
      {admitted:true},{goals:r.goals+'\n#eval 1'},{trace:[]},{resguardo:'inférido'},{revision_id:'0'.repeat(64)},{extra:null}]){
    await assert.rejects(construirLean({...r,...mutation},doc,reg));
  }
  assert.deepEqual(r.positions,[hecho]);
  assert.equal(r.revision_id,PERFILES[perfil].revision_id);
});

test('un dato adicional no revoca una contradicción. Se separan revisiones de completaciones',()=>{
  const f={excepcion_legal_aplicable:true,persona_interesada:null};
  const a=cambiosMinimos('138.2',f,'supported');
  assert.equal(a.minimo,3);
  assert.equal(a.alternativas.length,1);
  assert.equal(a.alternativas[0].filter(x=>x.rectifica).length,1);
  assert.equal(a.completando,null);
  assert.equal(cambiosMinimos('138.2',{},'blocked').alternativas.length,3);
  assert.equal(cambiosMinimos('138.2',{},'blocked').completando,1);
  assert.equal(cambiosMinimos('138.2',{},'supported').completando,3);
  assert.equal(cambiosMinimos(perfil,{[hecho]:true},'supported').minimo,0);
  assert.throws(()=>cambiosMinimos(perfil,{},'vinculante'));
});

test('mínimos exactos para los dos resultados definidos en las 240 entradas',async()=>{
  const {censo}=await import('../docs/censo.mjs');
  for(const f of censo()){
    const facts=Object.fromEntries(f.positions.map((n,i)=>[n,f.estados[i]]).filter(([,v])=>v!=='absent'));
    for(const meta of ['supported','blocked']){
      const x=cambiosMinimos(f.perfil,facts,meta);
      const bloqueos=f.trace.filter(t=>t.state==='blocks').length;
      const pendientes=f.trace.filter(t=>t.assumed===null).length;
      const minimo=meta==='supported'?bloqueos+pendientes:bloqueos?0:1;
      assert.equal(x.minimo,minimo);
      assert.equal(x.completando,f.model_result!=='open'&&f.model_result!==meta?null:minimo);
      assert.equal(x.alternativas.length,meta==='supported'||bloqueos?1:f.positions.length);
      for(const ruta of x.alternativas){
        assert.equal(ruta.length,minimo);
        assert.equal(new Set(ruta.map(t=>t.premise_id)).size,minimo);
        const copia={...facts};
        for(const t of ruta){
          assert.equal(t.rectifica,typeof copia[t.premise_id]==='boolean');
          copia[t.premise_id]=t.valor;
        }
        assert.equal(evaluar(f.perfil,copia).model_result,meta);
      }
    }
  }
});
