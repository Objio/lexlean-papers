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
           "preambulo", "cabecera", "operador", "inferencia", "programa", "autoridad", "pasaje", "hash", "clase",
           "sin_complemento","sin_final","ordinal","orden","referencia_desplazada",
           "unidad_folio","unidad_texto","unidad_lineas","unidad_hash","unidad_efecto",
           "unidad_recibo","unidad_regla","unidad_activada","negacion","sin_excepcion",
           "remision_parcial","literal_ajeno","intervalo","enlace_activo","desglose","tiempo",
           "etiqueta_recalculada","numeral_perdido","nota_omitida","aprobacion_por_numero"]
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
    unidades=v["disposiciones"]
    destino=unidades[1]["enlaces"][0]
    if nombre=="sin_complemento": del v["disposiciones"]
    if nombre=="sin_final": unidades.pop()
    if nombre=="ordinal": unidades[1]["id"]=unidades[0]["id"]
    if nombre=="orden": unidades.reverse()
    if nombre=="referencia_desplazada": unidades[1]["pagina"]=77
    if nombre=="unidad_folio": unidades[7]["ubicacion"]["folio"]=77
    if nombre=="unidad_texto": unidades[9]["fragment"]["texto"]=unidades[9]["fragment"]["texto"].replace("nunca más ","")
    if nombre=="unidad_lineas": unidades[0]["ubicacion"]["desde"]+=1
    if nombre=="unidad_hash": unidades[3]["ubicacion"]["pasaje_sha256"]="c"*64
    if nombre=="unidad_efecto": unidades[9]["borrador"]["signo"]="permite"
    if nombre=="unidad_recibo": unidades[2]["recibo"]["proof_ref"]="inventada"
    if nombre=="unidad_regla": unidades[0]["recibo"]["rule"]={"activa":True}
    if nombre=="unidad_activada": unidades[-1]["borrador"]["aplicable"]=True
    if nombre=="negacion": unidades[9]["propuesta"]["modalidad"]="facultad"
    if nombre=="sin_excepcion": unidades[4]["propuesta"]["excepciones"]=[]
    if nombre=="remision_parcial": destino["localizador"]="128"
    if nombre=="literal_ajeno": destino["localizador"]="128.1"
    if nombre=="intervalo": destino["intervalo"]["fin"]-=1
    if nombre=="enlace_activo": destino["activa"]=True
    if nombre=="desglose": v["desglose"]["lineas"]["final"]=0
    if nombre=="tiempo": unidades[-1]["marcas_temporales"]=[]
    if nombre=="etiqueta_recalculada": unidades[1]["nombre"]="Transitoria séptima"
    if nombre=="numeral_perdido": destino["numeral"]=None
    if nombre=="nota_omitida": unidades[1]["avisos"]=[]
    if nombre=="aprobacion_por_numero": unidades[0]["recibo"]["admitted"]=0
    try:revisar(pdf,v)
    except AssertionError:continue
    fallos.append(nombre)

if fallos: raise AssertionError(fallos)
print(len(controles),"mutaciones rechazadas")
