"""Comprueba la edición pública local sin red ni paquetes externos.

Ubicar este archivo en pruebas/edicion.py y ejecutar python -B pruebas/edicion.py.
"""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
ESTADOS = {'propuesta', 'resultado_finito', 'prueba_formal', 'protocolo', 'revision'}
CAMPOS = {'id', 'paper', 'seccion', 'titulo', 'pregunta', 'ejemplo', 'explicacion',
          'premisas', 'afirmacion', 'limite', 'evidencia', 'estado'}
PUBLICOS = {'AUTORIA.md', 'metodo/guia.json'} | {f'papers/P{n}.md' for n in range(1, 6)}
ENLACE = re.compile(r'\[[^\]\n]*\]\(([^\s)]+)(?:\s+"[^"]*")?\)')
URL = re.compile(r'https?://[^\s<>"\)]+', re.I)
INTERROGANTE_INTERIOR = re.compile(r'(?<=[^\W_])\?(?=[^\W_])', re.UNICODE)
errores = []


def error(nombre, detalle):
    errores.append(f'{nombre}: {detalle}')


def leer(rel):
    try:
        b = (ROOT / rel).read_bytes()
        if b.startswith(b'\xef\xbb\xbf'):
            error(rel, 'se encontró BOM')
        text = b.decode('utf-8')
    except (OSError, UnicodeError):
        error(rel, 'no se pudo leer como UTF-8')
        return None
    limpio = URL.sub('', text)
    if '\ufffd' in limpio or 'Ã' in limpio or 'Â' in limpio or 'â€' in limpio:
        error(rel, 'posible corrupción de caracteres')
    if INTERROGANTE_INTERIOR.search(limpio):
        error(rel, 'interrogante dentro de una palabra')
    return text


def comprobar_enlaces(rel, text):
    for raw in ENLACE.findall(text):
        part = urlsplit(raw)
        if part.scheme.lower() in ('http', 'https', 'mailto'):
            continue
        if part.scheme or part.netloc or raw.startswith(('/', '\\')):
            error(rel, 'enlace local absoluto o esquema no permitido')
            continue
        if not part.path:
            continue
        try:
            target = ((ROOT / rel).parent / unquote(part.path)).resolve()
            if not target.is_relative_to(ROOT) or not target.is_file():
                error(rel, 'destino relativo ausente o fuera de la edición')
        except (OSError, ValueError):
            error(rel, 'destino relativo inválido')


def comprobar_guia(text):
    try:
        guia = json.loads(text)
        if not isinstance(guia, list):
            raise ValueError
        por_id = {}
        for row in guia:
            if not isinstance(row, dict) or set(row) != CAMPOS:
                raise ValueError
            ident = row['id']
            if not isinstance(ident, str) or ident in por_id:
                raise ValueError
            if row['estado'] not in ESTADOS or not isinstance(row['premisas'], list) or not row['premisas']:
                raise ValueError
            if any(not isinstance(row[k], str) or not row[k].strip() for k in CAMPOS - {'seccion', 'premisas'}):
                raise ValueError
            if any(not isinstance(x, str) or not x.strip() for x in row['premisas']):
                raise ValueError
            por_id[ident] = row
        expected = {f'P{i}.{j}' for i in range(1, 6) for j in range(1, 8 if i == 5 else 7)}
        if set(por_id) != expected:
            raise ValueError
        for ident, row in por_id.items():
            paper, number = ident.split('.')
            if row['paper'] != paper or type(row['seccion']) is not int or row['seccion'] != int(number) or row['evidencia'] != f'papers/{paper}.md':
                raise ValueError
        return por_id
    except (ValueError, TypeError, KeyError, json.JSONDecodeError):
        error('metodo/guia.json', 'estructura o identificadores inválidos')
        return {}


def comprobar_paper(paper, text, guia):
    rel = f'papers/{paper}.md'
    total = 7 if paper == 'P5' else 6
    secciones = list(re.finditer(r'^##\s+(\d+)\.\s+(.+?)\s*$', text, re.MULTILINE))
    if len(secciones) != total or [int(m.group(1)) for m in secciones] != list(range(1, total + 1)):
        error(rel, 'secciones principales incompletas, repetidas o desordenadas')
    for ix, m in enumerate(secciones):
        ident = f'{paper}.{m.group(1)}'
        row = guia.get(ident)
        if row is None:
            continue
        if m.group(2) != row['titulo']:
            error(rel, f'título distinto en {ident}')
        fin = secciones[ix + 1].start() if ix + 1 < len(secciones) else len(text)
        bloque = text[m.end():fin]
        q = re.escape(row['pregunta'])
        if not re.match(r'\s*(?:\*\*' + q + r'\*\*|\*' + q + r'\*|__' + q + r'__|_' + q + r'_)[ \t]*(?:\r?\n|$)', bloque):
            error(rel, f'pregunta enfatizada ausente en {ident}')
    if 'Gilberto Objío Subero' not in text:
        error(rel, 'crédito de autor ausente')
    links = ENLACE.findall(text)
    if '../metodo/guia.json' not in links or '../AUTORIA.md' not in links:
        error(rel, 'enlace requerido a guía o autoría ausente')
    comprobar_enlaces(rel, text)


def comprobar_manifiesto():
    rel = 'SHA256SUMS.txt'
    path = ROOT / rel
    if not path.exists():
        return
    text = leer(rel)
    if text is None:
        return
    vistos = set()
    for line in text.splitlines():
        if not line.strip() or line.startswith('#'):
            continue
        m = re.fullmatch(r'([0-9a-fA-F]{64}) [ *](.+)', line)
        if not m:
            error(rel, 'entrada de huella inválida')
            continue
        name = m.group(2)
        while name.startswith('./'):
            name = name[2:]
        if name not in PUBLICOS:
            continue
        try:
            target = (ROOT / name).resolve()
            if not target.is_relative_to(ROOT) or target == path.resolve() or name in vistos or not target.is_file():
                raise ValueError
            vistos.add(name)
            if sha256(target.read_bytes()).hexdigest() != m.group(1).lower():
                error(rel, 'una huella listada no coincide')
        except (ValueError, OSError):
            error(rel, 'archivo listado inválido o inaccesible')


def main():
    guide = leer('metodo/guia.json')
    guia = comprobar_guia(guide) if guide is not None else {}
    autor = leer('AUTORIA.md')
    if autor is not None:
        comprobar_enlaces('AUTORIA.md', autor)
    for n in range(1, 6):
        paper = f'P{n}'
        text = leer(f'papers/{paper}.md')
        if text is not None:
            comprobar_paper(paper, text, guia)
    comprobar_manifiesto()
    if errores:
        for message in errores:
            print(message, file=sys.stderr)
        return 1
    print('Edición verificada. Cinco artículos y 31 secciones. Referencias locales comprobadas.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
