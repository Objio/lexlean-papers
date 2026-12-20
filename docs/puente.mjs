// Adaptación declarativa limitada: el manifiesto no identifica el binario Python.
import { ANCLAS, PERFILES } from './anclas.mjs';

const COMPILER = 'adaptador-js/1; build=sha256-manifiesto-no-binario';
const SCHEMA = 'rd.review-ir/1';
// La huella cubre este manifiesto y los datos, no los bytes ejecutables de JS.
const manifiesto = {compiler:COMPILER, schema:SCHEMA, anclas:ANCLAS, perfiles:PERFILES};
const HUELLA_MANIFIESTO = '2976620724ef7fe0f76f620cc02173f1839478967f2a531727dbf744ad9c2cfa';
const espacio = /[\p{White_Space}\u001c-\u001f]+/gu;
const espaciosBorde = /^[\p{White_Space}\u001c-\u001f]+|[\p{White_Space}\u001c-\u001f]+$/gu;

function jsonCanonico(value) {
  if (Array.isArray(value)) return '[' + value.map(jsonCanonico).join(',') + ']';
  if (value && typeof value === 'object') return '{' + Object.keys(value).sort()
    .map(k => JSON.stringify(k) + ':' + jsonCanonico(value[k])).join(',') + '}';
  return JSON.stringify(value);
}
async function sha(s) {
  const hash = await globalThis.crypto.subtle.digest('SHA-256', new TextEncoder().encode(s));
  return Array.from(new Uint8Array(hash), x => x.toString(16).padStart(2,'0')).join('');
}
async function digest(v) { return sha(jsonCanonico(v)); }

export async function compilar(entrada) {
  // Las dos instantáneas quedan fijadas antes de ceder el control al navegador.
  if (!entrada || typeof entrada !== 'object' || Array.isArray(entrada) ||
      ![Object.prototype, null].includes(Object.getPrototypeOf(entrada)) ||
      Reflect.ownKeys(entrada).length !== 3) throw new TypeError('Contrato inválido');
  const fragment = {};
  for (const clave of ['norma', 'localizador', 'texto']) {
    const d = Object.getOwnPropertyDescriptor(entrada,clave);
    if (!d?.enumerable || !Object.hasOwn(d,'value') || typeof d.value !== 'string')
      throw new TypeError('Contrato inválido');
    fragment[clave] = d.value;
  }
  const catalogo = structuredClone(manifiesto);
  if (await digest(catalogo) !== HUELLA_MANIFIESTO) throw new Error('Integridad del manifiesto alterada');
  for (const [k,v] of Object.entries(fragment)) {
    if (typeof v !== 'string' || !v.replace(espaciosBorde,'') || /[\ud800-\udbff](?![\udc00-\udfff])|(?<![\ud800-\udbff])[\udc00-\udfff]/u.test(v) ||
        [...v].length > (k === 'texto' ? 16000 : 100)) throw new TypeError('Fragmento inválido');
  }
  const input = await digest(fragment);
  const hash = await sha(fragment.texto.normalize('NFC').replace(espaciosBorde,'').replace(espacio,' '));
  const coincidencias = catalogo.anclas.filter(a => a.norma === fragment.norma && a.localizador === fragment.localizador);
  let reason = null;
  if (fragment.norma.toUpperCase().startsWith('LEY-107-13') ||
      (fragment.norma === 'CONSTITUCION-2024' && fragment.localizador === '278')) reason = 'quarantine';
  else if (!coincidencias.length) reason = 'unmapped';
  else if (coincidencias[0].sha256 !== hash) reason = 'text_mismatch';
  else if (coincidencias.length !== 1) reason = 'ambiguous_anchor';
  else if (fragment.norma !== 'CONSTITUCION-2024' || !Object.hasOwn(catalogo.perfiles, fragment.localizador)) reason = 'untyped_anchor';
  else if (hash !== catalogo.perfiles[fragment.localizador].locator.passage_sha256) reason = 'text_mismatch';
  const receipt = {schema:SCHEMA, compiler:COMPILER, build_sha256:HUELLA_MANIFIESTO, input_sha256:input,
    binding:false, admitted:false, proof_ref:null, status:reason ? 'abstain':'candidate', reason,
    rule:null, source:null, edition:null, locator:null, rule_id:null, revision_id:null, program:[]};
  if (!reason) Object.assign(receipt, structuredClone(catalogo.perfiles[fragment.localizador]));
  receipt.compile_run_id = await digest(receipt);
  return receipt;
}
