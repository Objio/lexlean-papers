"""Controles negativos de la exportación completa de la edición de referencia."""
import copy
import json
import sys
from pathlib import Path

from constitucion import revisar

if len(sys.argv) != 3:
    raise SystemExit("Indique el PDF de referencia y la exportación completa en JSON")
pdf=Path(sys.argv[1])
s=json.loads(Path(sys.argv[2]).read_text(encoding="utf8"))
revisar(pdf,s)
for nombre in ["fragmento", "loc", "folio", "duplicado", "norma", "recibo", "pdf"]:
    v=copy.deepcopy(s)
    n=next(x for x in v['segmentos'] if x['fragment']['localizador']=='69.10')
    if nombre=="fragmento": n['fragment']['texto']='otro'
    if nombre=="loc": n['pagina']=25
    if nombre=="folio":v["folios_impresos"][23]=24
    if nombre=="duplicado": v['segmentos'].append(n)
    if nombre=="norma": n['fragment']["norma"]="LEY"
    if nombre=="recibo": n["recibo"]["admitted"]=True
    if nombre=="pdf":v["sha256"]="0"*64
    try:revisar(pdf,v)
    except AssertionError:continue
    raise AssertionError(nombre)
print("7 mutaciones rechazadas")
