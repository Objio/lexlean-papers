import {test} from 'node:test';
import assert from 'node:assert/strict';
import {lectura} from '../docs/segmentos.mjs';
import * as fuente from '../docs/fuente.mjs';

test('la negación de futuro conserva su alcance con más entre el adverbio y el verbo',()=>{
  for(const t of ['Nunca más podrá presentarse.','Nunca\nmás\npodrán entrar.','Nunca MÁS podrá actuar.',
    'Nunca más se permite la entrada.','No podrá ir.','Nunca podrá pedirlo.','Nunca ma\u0301s podra ingresar.']){
    assert.equal(lectura(t).modalidad,'prohibición',t);
  }
  assert.equal(lectura('Podrá actuar.').modalidad,'facultad');
  assert.equal(lectura('Nunca más podrá firmar. Podrá leer.').modalidad,'varias señales');
  assert.equal(lectura('Nunca más. Podrá actuar.').modalidad,'facultad');
  assert.equal(lectura('No se prohíbe debatir.').modalidad,'por revisar');
});
test('por excepción va en excepciones y las fórmulas temporales conservan su contexto',()=>{
  for(const t of ['Por excepción al artículo 1, procede el examen.','Por excepción a lo dispuesto en el artículo 1, se suspende.',
    'Las disposiciones citadas, por excepción, quedan pendientes.']){
    const x=lectura(t);assert.equal(x.excepciones.length,1);assert.deepEqual(x.condiciones,[]);
    assert.ok(t.includes(x.excepciones[0]));
  }
  for(const t of ['Hasta tanto se publique, queda pendiente.','En el caso de que proceda, se aplica.']){
    const x=lectura(t);assert.equal(x.condiciones.length,1);assert.deepEqual(x.excepciones,[]);
    assert.ok(t.includes(x.condiciones[0]));
  }
});
test('distingue el numeral del artículo y el literal del numeral',()=>{
  assert.equal(typeof fuente.referenciasExpresas,'function');
  assert.deepEqual(fuente.referenciasExpresas('artículo 128, numeral 2), literal d), de esta Constitución y artículo 81.'),
    [{articulo:'128',numeral:'2',literal:'d'},{articulo:'81',numeral:null,literal:null}]);
  assert.deepEqual(fuente.referenciasExpresas('Constitución del año 2002.'),[]);
  assert.throws(()=>fuente.referenciasExpresas('artículo 128, literal d)'),/remisión/i);
  assert.throws(()=>fuente.referenciasExpresas('artículo 128, numeral X)'),/remisión/i);
});
test('no elige otro literal d cuando falta el del numeral solicitado',()=>{
  const texto='2) Facultad. a) Conocer; d) Cotejar actos; e) Revisar.';
  const r=fuente.limitesLiteral(texto,'d');
  assert.equal(texto.slice(r.inicio,r.fin),'d) Cotejar actos;');
  assert.throws(()=>fuente.limitesLiteral('1) Título. a) Actuar; b) Revisar.','d'),/literal/i);
  assert.throws(()=>fuente.limitesLiteral(texto+' d) Repetición.','d'),/literal/i);
  assert.throws(()=>fuente.limitesLiteral(texto,'d.*'),/literal/i);
});
