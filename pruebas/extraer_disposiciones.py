"""Contraste local de disposiciones. Solo emite huellas y metadatos agregados."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import unicodedata
import fitz

PDF_HASH = '0f4da013601cbb9dda0cd6ec7695611180ec0d1af51550041ed67875f56dcaa3'
MARCADORES = [
    'Primera:', 'Segunda:', 'Tercera:', 'Cuarta:', 'Quinta:', 'Sexta:',
    'S\u00e9ptima:', 'Octava:', 'Novena:', 'D\u00e9cima:', 'Disposici\u00f3n final:'
]
IDS = [f'DT{i:02}' for i in range(1, 11)] + ['DF']

def huella(data):
    return hashlib.sha256(data).hexdigest()

def verificar_pdf(data):
    if huella(data) != PDF_HASH:
        raise ValueError('La huella de entrada no coincide')

def normalizar(texto):
    return ' '.join(unicodedata.normalize('NFC', texto).split())

def extraer(pdf):
    raw = pdf.read_bytes()
    verificar_pdf(raw)
    doc = fitz.open(stream=raw, filetype='pdf')
    if len(doc) != 96:
        raise ValueError('Paginación inesperada')
    lineas=[]
    folios={}
    for indice in (75, 76):
        page=doc[indice]
        for bloque in page.get_text('dict', sort=True)['blocks']:
            for linea in bloque.get('lines', []):
                texto=''.join(s['text'] for s in linea['spans']).strip()
                x0,y0,x1,y1=linea['bbox']
                if not texto: continue
                folio=re.fullmatch(r'-\s*(\d+)\s*-', texto)
                if folio and y1 < 60:
                    if indice+1 in folios: raise ValueError('Folio ambiguo')
                    folios[indice+1]=int(folio.group(1))
                elif 60 <= y0 and y1 <= page.rect.height-40:
                    lineas.append((indice+1, y0, x0, texto))
    doc.close()
    lineas.sort(key=lambda e:(e[0],e[1],e[2]))
    if folios != {76:78,77:79}: raise ValueError('Folios inesperados')
    titulo=normalizar('DE LAS DISPOSICIONES TRANSITORIAS')
    final=normalizar('DISPOSICI\u00d3N FINAL')
    def indices_iguales(valor):
        return [i for i,l in enumerate(lineas) if normalizar(l[3])==valor]
    inicios=[i for i,l in enumerate(lineas) if any(l[3].startswith(m) for m in MARCADORES)]
    encabezados=indices_iguales(titulo)
    finales=indices_iguales(final)
    cierres=[i for i,l in enumerate(lineas) if l[3].startswith('DADA Y PROCLAMADA')]
    if len(encabezados)!=1 or len(finales)!=1 or len(cierres)!=1 or len(inicios)!=11:
        raise ValueError('Marcadores o rúbricas ambiguos')
    if not (encabezados[0]<inicios[0] and inicios[9]<finales[0]<inicios[10]<cierres[0]):
        raise ValueError('Orden inesperado')
    datos=[]
    for j, (ident,marcador) in enumerate(zip(IDS,MARCADORES)):
        start=inicios[j]
        if not lineas[start][3].startswith(marcador): raise ValueError('Secuencia inesperada')
        end=finales[0] if j==9 else cierres[0] if j==10 else inicios[j+1]
        if start >= end: raise ValueError('Límites inesperados')
        cuerpo=normalizar(' '.join(lineas[i][3] for i in range(start,end)))
        if not cuerpo.startswith(marcador) or len(cuerpo)<=len(marcador):
            raise ValueError('Cuerpo vacío o sin marcador')
        pagina=lineas[start][0]
        datos.append({'id':ident,'pagina_fisica':pagina,'folio_impreso':folios[pagina],
                      'longitud_caracteres':len(cuerpo),'sha256':huella(cuerpo.encode('utf8'))})
    return datos

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pdf',type=Path)
    parser.add_argument('--out',type=Path,required=True)
    a=parser.parse_args()
    try:
        data=extraer(a.pdf)
        # Control negativo sobre la función de integridad, sin modificar el PDF.
        original=a.pdf.read_bytes()
        mutado=bytes([original[0]^1])+original[1:]
        try:
            verificar_pdf(mutado)
        except ValueError:
            pass
        else:
            raise ValueError('No se detectó mutación')
        result={'pdf_sha256':PDF_HASH,'normalizacion':'NFC y espacios consecutivos reducidos con split/join',
                'limites':'geometría y secuencia de marcadores, rúbrica final y cierre',
                'control_mutacion':'detectada','disposiciones':data}
        with a.out.open('x',encoding='utf8',newline='\n') as f:
            json.dump(result,f,ensure_ascii=False,indent=2)
            f.write('\n')
        print('Se cotejaron las once disposiciones y se detectó la mutación.')
        return 0
    except (OSError,ValueError,RuntimeError):
        print('Revisa la entrada, la geometría, los límites y la ruta nueva de salida.')
        return 1

if __name__=='__main__': raise SystemExit(main())
