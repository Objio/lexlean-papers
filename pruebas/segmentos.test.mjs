import { test } from 'node:test';
import assert from 'node:assert/strict';
import { segmentar, lectura, modeloVoto } from '../docs/segmentos.mjs';

test('localiza un artículo que cruza páginas y distingue un inciso de la remisión interna',()=>{
  const s=segmentar(['ESTATUTO\nArtículo 69.- Garantías.\n9) Conforme al artículo 75, es obligatorio\n','- 26 -\nactuar.\n10) Se aplican las garantías.\nArtículo 70.- Otro texto.']);
  const i=s.find(x=>x.ref==='69.10');
  assert.equal(i.texto,'10) Se aplican las garantías.');
  assert.equal(i.pagina,2);
  assert.equal(s.filter(x=>x.ref==='75').length,0);
  assert.equal(s.find(x=>x.ref==='69').fin,2);
  assert.ok(s.find(x=>x.ref==='69.9').texto.endsWith('actuar.'));
  assert.ok(s.some(x=>x.ref==='70'));
});

test('preserva metadatos, localizadores duplicados y texto no segmentado sin elegir en secreto',()=>{
  const s=segmentar(['ARTÍCULO 8. Toda decisión debe estar fundada.\nArt. 8.- Otra lectura.']);
  assert.equal(s.filter(x=>x.ref==='8'&&x.ambiguo).length,2);
  assert.equal(segmentar(['Anexo sin numeración.'])[0].ref,'p.1');
  assert.throws(()=>segmentar(['','  ']), /texto|OCR/i);
  assert.equal(segmentar(['Artículo 8¹.- Este es el octavo.'])[0].ref,'8');
  assert.ok(segmentar(['Artículo 8¹.- Este es el octavo.'])[0].nota);
  assert.equal(segmentar(['Artículo 81.- El siguiente.'])[0].ref,'81');
  assert.equal(segmentar(['Art. 8 bis.- Regla.'])[0].ref,'8 bis');
});

test('propone modalidad y dependencias sin convertir una coincidencia en autoridad',()=>{
  const a = lectura('Artículo 4.- El órgano deberá motivar su decisión, salvo lo dispuesto en el artículo 12.');
  assert.equal(a.modalidad,'obligación');
  assert.deepEqual(a.remisiones,['12']);
  assert.ok(a.excepciones.length);
  assert.equal(lectura('Artículo 7.- Se prohíbe resolver el fondo.').modalidad,'prohibición');
  assert.equal(lectura('Nada sobre este punto.').modalidad,'por revisar');
});
test('unanimidad sin quórum, igualdad y modelo finito',()=>{
  assert.deepEqual(modeloVoto(32,16,16),{quorum:false,estricto:true,inclusivo:true,decisionEstricta:false,decisionInclusiva:false});
  const s=modeloVoto(32,18,12);
  assert.equal(s.decisionEstricta,false);assert.equal(s.decisionInclusiva,true);
  let n=0, faltan=0, bordes=0;
  for(let m=1;m<=32;m++)for(let p=0;p<=m;p++)for(let v=0;v<=p;v++){
    const z=modeloVoto(m,p,v);n++;if(z.estricto&&!z.quorum)faltan++;if(z.decisionEstricta!==z.decisionInclusiva)bordes++;
  }
  assert.deepEqual([n,faltan,bordes],[6544,591,90]);
  assert.throws(()=>modeloVoto(10,2,3));
  assert.throws(()=>modeloVoto(0,0,0));
});
