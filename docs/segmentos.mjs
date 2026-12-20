// Un encabezado abre un tramo. Una referencia en medio de una frase no lo abre.
// Los números en superíndice son llamadas de nota y no cifras del identificador.
const encabezado = /^(?:art[ií]culo|art\.)\s*(\d{1,6}(?:[-.]\d{1,3})?(?:\s+(?:bis|ter|qu[aá]ter)\b)?|[uú]nico)([⁰¹²³⁴⁵⁶⁷⁸⁹]*)(?=[.\s,):º°\-–—]|$)/iu;
const inciso = /^(\d{1,3})\s*\)\s*/;
// Una remisión que continúa la frase anterior (p. ej., «Capítulo II de la ley»)
// debe seguir dentro del artículo. Una rúbrica tiene fin de línea o separador.
const titulo = /^(?:(?:t[ií]tulo|cap[ií]tulo|secci[oó]n|subsecci[oó]n)\s+(?:[ivxlcdm]+|\d+)(?=$|[.:º°–—-]|\s+[.:–—-])|disposiciones (?:transitorias|finales)(?: y finales)?[.:]?$)/iu;
const cierre = /^DADA? (?:en|el)\b/u;
const limpiar = s => s.normalize('NFC').replace(/\s+/gu,' ').trim();

export function segmentar(paginas, sinAsignar=[]) {
  if (!Array.isArray(paginas) || paginas.some(p => typeof p !== 'string')) throw Error('Se esperan páginas de texto.');
  const bloques = [];
  const padres = new Map();
  if(!Array.isArray(sinAsignar) || sinAsignar.length)throw Error('Se espera un registro de tramos vacío.');
  function conservar(pagina,linea,t) {
    const ultimo=sinAsignar.at(-1);
    if(ultimo && ultimo.pagina===pagina && ultimo.hasta+1===linea){
      ultimo.hasta=linea;
      ultimo.texto+='\n'+t;
    }else sinAsignar.push({pagina,desde:linea,hasta:linea,texto:t});
  }
  let art = null, n = null;
  function nuevo(ref,pagina,nota = false) {
    const bloque = { ref, pagina, fin:pagina, texto:'', nota, ambiguo:false };
    bloques.push(bloque);
    return bloque;
  }
  function agrega(b,t,p) {
    if (b) { b.texto += (b.texto ? ' ' : '') + t; b.fin = p; }
  }
  for (let i=0; i<paginas.length; i++) {
    let linea=0;
    for (const raw of paginas[i].split(/\r?\n/)) {
      linea++;
      const t = limpiar(raw);
      if (!t || /^(?:[-–—]\s*\d{1,4}\s*[-–—]|(?:Pág(?:ina)?\.? )?\d{1,4}\s+de\s+\d{1,4})$/i.test(t)) continue;
      if (titulo.test(t) || cierre.test(t)) {art = n = null; conservar(i+1,linea,t); continue;}
      let a = encabezado.exec(t);
      if(a){
        const resto=t.slice(a[0].length).trim();
        // Una remisión partida queda en el párrafo que la precede.
        const remite=/^(?:[,;)]|(?:de|del|en|numeral|inciso|apartado|párrafo|y|al|a)\b)/iu.test(resto);
        const soloReferencia=/^art/i.test(t)&&t[0]==='a'&&resto==='.';
        if(remite||soloReferencia)a=null;
      }
      if (a) {
        art = nuevo(a[1].toLowerCase(),i+1,!!a[2]);
        n = null;
      }
      if (!art) {conservar(i+1,linea,t);continue;}
      const sub = inciso.exec(t);
      if (sub) {
        n = nuevo(art.ref + '.' + sub[1], i+1,art.nota);
        padres.set(n,art.ref);
      }
      if (/^p[aá]rrafo\b/i.test(t)) n=null;
      agrega(art,t,i+1);
      agrega(n,t,i+1);
    }
  }
  if (!bloques.length) {
    sinAsignar.length=0; // en este caso el texto íntegro ya se conserva por página
    paginas.forEach((p,i)=>{
      const t=limpiar(p); if (t) agrega(nuevo('p.'+(i+1),i+1),t,i+1);
    });
  }
  if (!bloques.length) throw Error('El PDF no contiene texto extraíble. Aplica OCR y vuelve a cargarlo.');
  const contador = new Map();
  for (const b of bloques) contador.set(b.ref,(contador.get(b.ref)||0)+1);
  for (const b of bloques) b.ambiguo = contador.get(b.ref)>1 || contador.get(padres.get(b))>1;
  return bloques;
}

export function lectura(texto) {
  const t = limpiar(texto);
  // Marcas lingüísticas para revisión. Se retira la expresión negativa completa
  // antes de buscar la modalidad positiva que pueda aparecer dentro de ella.
  const signos = new Set();
  const ambigua=/(?<!\p{L})no\s+(?:se proh[ií]be|tiene[n]? derecho|es obligatori[ao]|queda prohibid[ao]|se obliga)(?!\p{L})/iu.test(t);
  const sinProhibiciones=t.replace(/(?<!\p{L})(?:se proh[ií]be|(?:no|nunca(?:\s+m[aá]s)?)\s+(?:podr[aá]n?|puede[n]?|se permite|debe[n]?|deber[aá]n?)|queda prohibid[ao])(?!\p{L})/giu,()=>{
    signos.add('prohibición');
    return ' ';
  });
  const modalidades=[
    ['obligación',/(?<!\p{L})(?:debe(?:n|r[áa]n?)?|es obligatori[ao]|tendr[aá]n? que|se obliga(?:n)? a)(?!\p{L})/iu],
    ['facultad',/(?<!\p{L})(?:podr[aá]n?|se permite|se autoriza|es competente)(?!\p{L})/iu],
    ['derecho',/(?<!\p{L})(?:tiene[n]? derecho|se reconoce el derecho)(?!\p{L})/iu],
  ];
  for (const [nombre,rx] of modalidades) if(rx.test(sinProhibiciones))signos.add(nombre);
  const remisiones = [...new Set([...t.replace(encabezado,'').matchAll(/(?<!\p{L})(?:art[ií]culo|art\.)\s*(\d{1,6}(?:\.\d{1,3})*(?:-[\p{L}\d]{1,4})?(?:\s+(?:bis|ter|qu[aá]ter)(?!\p{L}))?)/giu)].map(m=>m[1]))];
  const condiciones=[], excepciones=[];
  const marcas = [...t.matchAll(/(?<!\p{L})(siempre que|cuando|si|hasta tanto|en el caso de que|en caso de|salvo|excepto|a menos que|por excepción|con excepción de)(?!\p{L})/giu)];
  for(let i=0;i<marcas.length;i++){
    const actual=marcas[i];
    const tramo=t.slice(actual.index,marcas[i+1]?.index);
    const fin=/^(?:por excepción|hasta tanto|en el caso de que)$/iu.test(actual[1])?
      tramo.search(/[,;]|\.(?!\d)/u):tramo.search(/;|\.(?!\d)/u);
    const cita=(fin<0?tramo:tramo.slice(0,fin)).replace(/[,\s]+$/u,'');
    const destino=/^(?:salvo|excepto|a menos que|por excepción|con excepción de)$/iu.test(actual[1])?excepciones:condiciones;
    destino.push(cita);
  }
  return {
    modalidad:ambigua?'por revisar':signos.size===1?[...signos][0]:signos.size?'varias señales':'por revisar',
    condiciones, excepciones, remisiones,
  };
}

// Regla aritmética para estudiar quórum y umbrales. El acto y su fase son premisas externas.
export function modeloVoto(m,p,v) {
  if (![m,p,v].every(Number.isSafeInteger) || m<1 || m>1e9 || p<0 || v<0 || v>p || p>m)
    throw Error('Se requiere 0 ≤ votos ≤ presentes ≤ miembros y al menos un miembro.');
  const quorum = 2*p>m, estricto = 3*v>2*p, inclusivo = 3*v>=2*p;
  return {quorum,estricto,inclusivo,decisionEstricta:quorum&&estricto,decisionInclusiva:quorum&&inclusivo};
}
