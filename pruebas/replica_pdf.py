"""Contraste opcional de las 240 declaraciones con una descarga de la Constitución.

La entrada queda limitada a la edición e índice fijados en el plan. Las cadenas
para Lean se regeneran con los módulos de la copia local y no se leen del JSON.
"""
import argparse
import csv
from collections import Counter
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

if not __debug__:
    raise SystemExit("Ejecutar sin optimización")
RAIZ=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(RAIZ))
from conjeturas import procedencia as p
from comprobar_caso import _lean, archivo, leer
from verificar import version_lean
from pruebas.constitucion import revisar


def tabla(web):
    clases=p.particion([r["goals"] for r in web])
    coord={i:(grupo,j,len(g)) for grupo,g in enumerate(clases) for j,i in enumerate(g)}
    out=io.StringIO(newline="")
    csvw=csv.writer(out,lineterminator="\n")
    csvw.writerow(["fila","perfil","premisas","estados","resultado","grupo","posicion","tamano","objetivos_sha256"])
    for i,r in enumerate(web):
        csvw.writerow([i,r["perfil"],"|".join(r["positions"]),p.canon(r["estados"]).decode(),
                      r["model_result"],*coord[i],p.huella(r["goals"].encode())])
    return out.getvalue()


def cotejar(registros,web):
    p.exigir(len(registros)==len(web)==240)
    recibos=set()
    resguardos=set()
    fuente=p.plan()["documento"]["sha256"]
    for r,f in zip(registros,web):
        p.exigir(type(r) is dict and {"goals","resguardo","request","origin_id","review_id",
          "compile_run_id","locator","positions","trace","model_result","gates","admitted",
          "proof_ref","decision","binding","resguardo_sha256","goals_sha256"}<=set(r))
        p.exigir(r["binding"] is False and r["admitted"] is False and r["proof_ref"] is None and
                 r["decision"]=="abstain" and len(r["gates"])==6 and set(r["gates"].values())=={"unknown"})
        p.exigir(r["locator"]["article"]==f["perfil"] and r["request"]["documento"]["sha256"]==fuente)
        p.exigir(r["request"]["documento"]["pagina"]==r["locator"]["page"])
        for k in ("goals","model_result","positions","trace"):
            p.exigir(p.canon(r[k])==p.canon(f[k]))
        esperado={k:v for k,v in zip(f["positions"],f["estados"]) if v!="absent"}
        p.exigir(p.canon(r["request"]["facts"])==p.canon(esperado))
        p.exigir(r["review_id"]==p.huella(p.canon([r["compile_run_id"],r["trace"]])))
        p.exigir(r["origin_id"]==p.huella(p.canon({k:v for k,v in r.items() if k!="origin_id"})))
        for k,n in [("goals",3),("resguardo",2)]:
            p.exigir(r[k+"_sha256"]==p.huella(r[k].encode("utf8")))
            p.exigir(r[k].count("example : ")==n and "#" not in r[k])
        p.exigir(fuente in r["resguardo"] and r["review_id"] in r["resguardo"])
        recibos.add(r["origin_id"])
        resguardos.add(r["resguardo"])
    p.exigir(len(recibos)==len(resguardos)==240)


def reproducir(pdf,exportacion,lean):
    datos=leer(archivo(exportacion))
    revisar(pdf,datos)
    partes=datos["segmentos"]+datos["disposiciones"]
    p.exigir(p.huella(p.canon([x["fragment"] for x in partes]))==p.plan()["documento"]["fragmentos_sha256"])
    entradas={x["fragment"]["localizador"]:dict(fragment=x["fragment"],documento={
        "sha256":datos["sha256"],"id":x["id"],"pagina":x["pagina"]})
        for x in partes if x["recibo"]["status"]=="candidate"}
    p.exigir(sorted(entradas)==p.plan()["poblacion"]["perfil"])
    # Solo coordenadas y pasajes cotejados. El módulo local construye todas las filas desde cero.
    env={k:v for k,v in os.environ.items() if k not in ("NODE_OPTIONS","NODE_PATH")}
    r=subprocess.run([shutil.which("node") or "node",str(RAIZ/"pruebas/lote.mjs")],
        cwd=RAIZ,env=env,capture_output=True,input=p.canon(entradas),timeout=90)
    p.exigir(r.returncode==0 and not r.stderr)
    registros=leer(r.stdout)
    web=p.navegador()
    p.contrastar(web,p.enumerar())
    cotejar(registros,web)
    p.exigir(tabla(web).encode()==(RAIZ/"evidencia/filas_procedencia.csv").read_bytes())
    base=(RAIZ/"formal/ReviewIR.lean").read_text(encoding="utf8")
    reg=(RAIZ/"formal/Registro.lean").read_text(encoding="utf8").removeprefix("import ReviewIR\n")
    cab=base+"\n"+reg+"\nopen Lexlean.ReviewIR\n"
    bloques=[]
    for i,r in enumerate(registros):
        nombre="Prueba"+str(i)
        bloques.append("namespace "+nombre+"\n"+r["goals"]+"\n"+r["resguardo"]+"\nend "+nombre+"\n")
    version=version_lean(subprocess.run([lean,"--version"],capture_output=True,encoding="utf8",
                                         timeout=20,check=True).stdout)
    for i in range(0,len(bloques),40):
        q=_lean(lean,cab+"\n".join(bloques[i:i+40]))
        p.exigir(q.returncode==0 and not (q.stdout+q.stderr).strip())
        print(version,"verificadas",i+40,"de",len(bloques),file=sys.stderr,flush=True)
    digest=p.huella(p.canon([[r["origin_id"],r["goals_sha256"],r["resguardo_sha256"]] for r in registros]))
    return {"protocolo":"lexleanrd.revision-documental/1","pdf_sha256":datos["sha256"],
            "perfiles":len(entradas),"filas":len(registros),
            "objetivos":sum(b.count("example : ") for b in bloques),
            "grupos_antes_de_recuperar":len(set(r["goals"] for r in registros)),
            "grupos_con_resguardo":len(set(r["resguardo"] for r in registros)),
            "tabla_sha256":p.huella(tabla(web).encode()),"recibos_sha256":digest,
            "resultados":dict(Counter(r["model_result"] for r in registros)),
            "decisiones":dict(Counter(r["decision"] for r in registros)),
            "limite":"Verifica supuestos hipotéticos y su representación en una edición concreta."}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf",type=Path)
    parser.add_argument("exportacion",type=Path)
    parser.add_argument("--lean",default=shutil.which("lean") or "lean")
    parser.add_argument("--comprobar",action="store_true",help="Comparar con el informe publicado")
    a=parser.parse_args()
    informe=reproducir(a.pdf,a.exportacion,a.lean)
    if a.comprobar:
        p.exigir(p.canon(informe)==p.canon(leer((RAIZ/"evidencia/revision_pdf.json").read_bytes())))
    print(json.dumps(informe,ensure_ascii=False,indent=2))
