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
controles=["fragmento", "loc", "folio", "duplicado", "norma", "recibo", "pdf",
           "preambulo", "cabecera", "operador", "inferencia", "programa", "autoridad", "pasaje", "hash", "clase"]
fallos=[]
for nombre in controles:
    v=copy.deepcopy(s)
    n=next(x for x in v['segmentos'] if x['fragment']['localizador']=='69.10')
    if nombre=="fragmento": n['fragment']['texto']='otro'
    if nombre=="loc": n['pagina']=25
    if nombre=="folio":v["folios_impresos"][23]=24
    if nombre=="duplicado": v['segmentos'].append(n)
    if nombre=="norma": n['fragment']["norma"]="LEY"
    if nombre=="recibo": n["recibo"]["admitted"]=True
    if nombre=="pdf":v["sha256"]="0"*64
    if nombre=="preambulo": del v['sin_clasificar'][0]
    if nombre=="cabecera": v['sin_clasificar'][2]['pagina']=3
    if nombre=="operador": n["recibo"]["rule"]["operator"]="ban"
    if nombre=="inferencia":
        p=next(x for x in v['segmentos'] if x['fragment']['localizador']=='185.2')
        p["borrador"]["signo"]="permite"
    if nombre=="programa": n["recibo"]["program"]=[]
    if nombre=="autoridad": v['binding']=True
    if nombre=="pasaje": n["recibo"]["locator"]["passage_sha256"]="1"*64
    if nombre=="hash": n["recibo"]["compile_run_id"]="0"*64
    if nombre=="clase": v["identificacion"]["completa"]=False
    try:revisar(pdf,v)
    except AssertionError:continue
    fallos.append(nombre)

if fallos: raise AssertionError(fallos)
print(len(controles),"mutaciones rechazadas")
