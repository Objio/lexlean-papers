"""Control editorial y de trazabilidad de la segunda edición. Ejecución sin red."""
import hashlib
import json
from pathlib import Path
import re
import sys
if not __debug__:
    raise SystemExit("Ejecutar sin optimización")
raiz=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(raiz))
from catalogar import generar, construir_indice

def leer(p):
    return (raiz/p).read_text(encoding="utf8")

catalogo=generar()
assert construir_indice(catalogo)==leer("INDICE.md")
assert catalogo==json.loads(leer("docs/conocimiento.json"))
assert catalogo["edicion"]==2 and catalogo["validacion_juridica"]=="pendiente"
secciones=catalogo["secciones"]
assert [f["id"] for f in secciones]==[f"P{i}.{j}" for i in range(1,6) for j in range(1,8 if i==5 else 7)]
assert len(catalogo["estudios"])==5
for e in catalogo["estudios"]:
    p=e["paper"]
    art=leer("papers/"+p+".md")
    assert "Edición 2" in art
    assert "metodo/identificacion.md" in art and "metodo/guia.json" in art
    for ruta,digest in e["archivos"].items():
        assert hashlib.sha256((raiz/ruta).read_bytes()).hexdigest()==digest
    assert {"papers/"+p+".md","papers/"+p+".pdf"}==set(e["archivos"])
    assert (raiz/("papers/"+p+".pdf")).read_bytes().startswith(b"%PDF-")
    for row in re.findall(r"\[[^\]]+\]\(((?:\.\./|serie/)[^)]+)\)",art):
        destino=(raiz/"papers"/row.split("#")[0]).resolve()
        assert destino.is_relative_to(raiz) and destino.is_file(),row
for f in secciones:
    assert f["materiales"] and f["ancla"]
    for r in f["materiales"]:
        assert (raiz/r["ruta"]).is_file() and r["titulo"].strip()
        assert hashlib.sha256((raiz/r["ruta"]).read_bytes()).hexdigest()==r["sha256"]
    assert set(f["seguir"])<=set(x["id"] for x in secciones) and f["id"] not in f["seguir"]
    assert f["estado"] in {"propuesta","resultado_finito","prueba_formal","protocolo","revision"}
    assert not re.search(r"(?:gs|file)://|github\.com/Objio/(?!lexlean-papers/)",json.dumps(f),re.I)
por={f["id"]:f for f in secciones}
assert {"metodo/procedencia.md","formal/Registro.lean"} <= {r["ruta"] for r in por["P3.2"]["materiales"]}
assert {"evidencia/procedencia.json","formal/Procedencia.lean","formal/Suplemento.lean"} <= {r["ruta"] for r in por["P3.5"]["materiales"]}
assert "comprobar_revision.py" in {r["ruta"] for r in por["P3.6"]["materiales"]}
assert {"metodo/disposiciones.md","evidencia/disposiciones.json"} <= {r["ruta"] for r in por["P2.3"]["materiales"]}
assert "metodo/disposiciones.md" in {r["ruta"] for r in por["P2.5"]["materiales"]}
assert "6.561" in por["P4.5"]["afirmacion"] and "65.536" in por["P4.5"]["afirmacion"]
assert "evidencia/identificacion.json" in {r["ruta"] for r in por["P4.5"]["materiales"]}
assert "280 errores" in por["P4.3"]["afirmacion"] and "560 reservas" in por["P4.3"]["afirmacion"]
assert catalogo["desempate"]==json.loads(leer("evidencia/coste-consejo.json"))
assert {"formal/CosteConsejo.lean","formal/ConteoConsejo.lean"} <= {r["ruta"] for r in por["P4.3"]["materiales"]}
assert "evidencia/administracion.json" in {r["ruta"] for r in por["P4.4"]["materiales"]}
assert "papers/serie/potencia/validation_p5.json" in {r["ruta"] for r in por["P5.5"]["materiales"]}
assert "730" in por["P5.5"]["ejemplo"]
assert por["P3.5"]["estado"]=="prueba_formal" and por["P5.3"]["estado"]=="protocolo"
assert "formal/Identificacion.lean" in leer("papers/P3.md")
assert "807.040" in leer("papers/P4.md") and "7.212" in leer("papers/P4.md")
assert catalogo["contraste"]["filas"]==4 and catalogo["contraste"]["desacuerdos_sin_prioridad"]==1
assert catalogo["contraste"]["solicitudes"]==json.loads(leer("evidencia/identificacion.json"))["solicitudes"]
assert all("videos/" not in leer(p) for p in ("INDICE.md","docs/conocimiento.json","docs/recorrido.mjs"))
assert all(not e["ancla"].startswith("#") and e["ancla"] in leer("INDICE.md") for e in secciones)
assert all(e["seguir"] for e in secciones)
assert "docs/evidencia.json" not in {r["ruta"] for f in secciones for r in f["materiales"]}
print("31 secciones enlazadas, 5 estudios con texto y PDF, huellas y controles de navegación.")
