import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import * as fuente from '../docs/fuente.mjs';
import {lectura, segmentar} from '../docs/segmentos.mjs';

test('el ejemplo reproducible conserva su identidad y no se confunde con la edición íntegra',async()=>{
  const ejemplo=await readFile(new URL('../docs/ejemplo.pdf', import.meta.url));
  const hash=await fuente.huella(ejemplo);
  assert.equal(hash,'bbaaf90ebad6bf2dfb23aa64fb8562bcd92460a7ddb2101a2da5edc310813b6b');
  const e=fuente.procedencia(hash);
  assert.equal(e.clase,'extracto');
  assert.equal(e.completa,false);
  assert.equal(e.paginaReferencia,24);
  const diferente=await fuente.huella(ejemplo.subarray(0,-1));
  assert.equal(fuente.procedencia(diferente).clase,'desconocida');
  assert.notEqual(diferente,hash);
  assert.throws(()=>fuente.procedencia('igual'), /huella/iu);
});

test('un archivo que solo usa la extensión PDF no abre el lector',async()=>{
  await assert.rejects(fuente.archivoPDF(new File(['texto sin cabecera'],'sentencia.pdf')),/PDF/u);
  await assert.rejects(fuente.archivoPDF(new File([],'vacio.pdf')),/PDF/u);
});

test('una palabra permitida en la negación no convierte una prohibición en una facultad',()=>{
  for (const texto of ['No podrá autorizarlo.', 'Queda prohibido remitir el expediente.',
        'No se permite el acto.', 'Se prohíbe entrar.', 'Nunca podrá hacerlo.']) {
    assert.equal(lectura(texto).modalidad,'prohibición',texto);
  }
  assert.equal(lectura('Podrá abrir. No podrá destruir.').modalidad,'varias señales');
  assert.equal(lectura('No deberá firmar.').modalidad,'prohibición');
  assert.equal(lectura('No se prohíbe remitirlo.').modalidad,'por revisar');
  assert.equal(lectura('La parte no tiene derecho al reintegro.').modalidad,'por revisar');
  assert.equal(lectura('Puede que tenga razón.').modalidad,'por revisar');
});

test('una remisión decimal y una negación no se cortan ni se convierten en dos artículos',()=>{
  const lectura1=lectura('Artículo 15.- Podrá actuar siempre que conste el artículo 69.10, salvo autorización especial.');
  assert.deepEqual(lectura1.remisiones,['69.10']);
  assert.match(lectura1.condiciones[0],/69\.10/);
  assert.ok(!lectura1.condiciones[0].includes('salvo'));
  assert.ok(lectura1.excepciones[0].includes('especial'));
  assert.equal(lectura('Art. 8.- El artículo 9-a y el artículo 42 bis.').remisiones.at(-1),'42 bis');
});

test('un numeral ambiguo o con llamada de nota hereda el riesgo del artículo padre',()=>{
  const bloques=segmentar(['Artículo 5¹.- Primera formulación\n2) regla A\nArtículo 5.- Segunda\n1) Regla B']);
  const n=bloques.find(b=>b.ref==='5.2');
  assert.equal(n.ambiguo,true);
  assert.equal(n.nota,true);
  assert.equal(bloques.find(b=>b.ref==='5.1').ambiguo,true);
});

test('un PDF propio produce un borrador trazable con preguntas de revisión, sin inventar autoridad',async()=>{
  const base='Artículo 10.- No podrá entrar cuando esté cerrado, salvo permiso escrito.';
  const tramo=segmentar([base])[0];
  const sha=await fuente.huella(new TextEncoder().encode('edición de ensayo'));
  const s=await fuente.preparar(tramo,sha,1);
  assert.equal(s.recibo.status,'abstain');
  assert.equal(s.propuesta.modalidad,'prohibición');
  assert.equal(s.borrador.schema,'lexleanrd.propuesta/1');
  assert.equal(s.borrador.aplicable,false);
  assert.equal(s.borrador.prueba,null);
  assert.deepEqual(s.borrador.fuente,{sha256:sha,localizador:'10',inicio:1,fin:1});
  assert.equal(s.borrador.signo,'prohibe');
  assert.equal(s.borrador.vigencia,'desconocida');
  assert.ok(s.borrador.pendientes.includes('competencia'));
  assert.equal(s.fragment.texto,base);
  assert.deepEqual(s.borrador.excepciones,s.propuesta.excepciones);
  assert.equal(s.borrador.condiciones.some(x=>x.includes('salvo')),false);
});

test('un pasaje extenso conserva su texto y se abstiene sin truncar',async()=>{
  const original='Artículo 7.- '+ 'texto '.repeat(3000).trim();
  const s=await fuente.preparar(segmentar([original])[0],'a'.repeat(64),1);
  assert.equal(s.recibo,null);
  assert.equal(s.fragment.texto,original);
  assert.match(s.avisos.join(' '),/sin truncar/);
});

test('las remisiones al inicio de línea no abren artículos espurios',()=>{
  const ejemplos=[
    'artículo 80, numeral 1) de esta Constitución, conforme dispone',
    'artículo 275 de esta Constitución. Párrafo IV.- Seguimiento.',
    'artículo 260.',
    'artículo 40, numeral 6), sin perjuicio de otros requisitos',
    'Artículo 10 del convenio antes citado.',
  ];
  for(const ref of ejemplos){
    const trozos=segmentar(['Artículo 1.- Cabe la remisión al\n'+ref+'\nArtículo 2.- Otro.']);
    assert.deepEqual(trozos.map(x=>x.ref),['1','2'],ref);
    assert.ok(trozos[0].texto.includes(ref));
  }
  assert.deepEqual(segmentar(['artículo 8.- Primera.\nARTÍCULO 9. Segunda.']).map(x=>x.ref),['8','9']);
});

test('la página física y el número impreso tienen procedencias diferentes',()=>{
  assert.equal(fuente.folioImpreso('- 26 -\nTexto del artículo'),26);
  assert.equal(fuente.folioImpreso('Título\n- 26 -\nSegundo bloque'),null);
  assert.equal(fuente.folioImpreso('26) Norma nueva.'),null);
  assert.equal(fuente.folioImpreso('  \n — 15 — \nTexto corriente'),15);
});

test('un título en mayúsculas o capitalización ordinaria no modifica el artículo anterior',()=>{
  for (const titulo of ['Capítulo II','CAPITULO II','Sección 3. Las excepciones','Título III — Alcance','Disposiciones finales']){
    const resultado=segmentar(['Artículo 1. Texto inicial.\n'+titulo+'\nRequisitos generales\nArtículo 2. Texto final.']);
    assert.equal(resultado[0].texto,'Artículo 1. Texto inicial.',titulo);
    assert.equal(resultado[1].ref,'2');
  }
  for (const linea of ['Capítulo II de la ley anterior, según su ámbito.','sección 3 del reglamento aplicable.', 'Dada en garantía la cosa queda vinculada.']){
    const r=segmentar(['Artículo 1. Regla que remite al\n'+linea]);
    assert.ok(r[0].texto.endsWith(linea),linea);
  }
});

test('se preservan por página el prólogo, los títulos y el texto sin anclar en documentos mixtos',()=>{
  const tramos=[];
  const s=segmentar(['  Antecedente sintético.\nDato previo obligatorio.', 'Artículo 1. A.\nCapítulo II\nRequisitos generales\nArtículo 2. B.\nTítulo III','- 7 -\nSobre la jurisdicción\nArtículo 3. C.'],tramos);
  assert.deepEqual(s.map(x=>x.ref),['1','2','3']);
  assert.deepEqual(tramos,[
    {pagina:1,desde:1,hasta:2,texto:'Antecedente sintético.\nDato previo obligatorio.'},
    {pagina:2,desde:2,hasta:3,texto:'Capítulo II\nRequisitos generales'},
    {pagina:2,desde:5,hasta:5,texto:'Título III'},
    {pagina:3,desde:2,hasta:2,texto:'Sobre la jurisdicción'},
  ]);
  const sinAnclas=[];
  assert.equal(segmentar(['Anexo sin identificar.'],sinAnclas)[0].ref,'p.1');
  assert.deepEqual(sinAnclas,[]);
});

test('la modalidad cotejada prevalece sobre una señal lingüística y no amplía una competencia',()=>{
  const efecto=fuente.efectoPropuesto;
  const candidato=operator=>({status:'candidate',rule:{operator}});
  assert.equal(efecto(candidato('ban'),'permite'),'prohibe');
  assert.equal(efecto(candidato('duty'),null),'obliga');
  assert.equal(efecto(candidato('power'),'permite'),'');
  assert.equal(efecto(candidato('constitutive'),'permite'),'');
  assert.equal(efecto(candidato('inesperada'),'obliga'),'');
  assert.equal(efecto({status:'abstain'},'obliga'),'obliga');
  assert.equal(efecto(null,'desconocido'),'');
});
