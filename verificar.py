"""Verificador reproducible del laboratorio LexLeanRD. Cada ejecución empieza desde cero."""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
PLAN = "plan/etapas.json"
RECIBO = "docs/evidencia.json"
SELLO = "1fbf64300f50008b23f62d8a2a75a94fd8b70f94821a3a23799c407ca7d89f40"
PY = [sys.executable, "-B"]
ARCHIVOS = {
    "B0": ["verificar.py", PLAN, "pruebas/etapas.py", ".gitattributes"],
    "B1": ["formal/Nucleo.lean", "pruebas/nucleo.py"],
    "B2": ["formal/Activacion.lean", "pruebas/activacion.py", "formal/Diagnostico.lean",
           "formal/ReviewIR.lean", "formal/Quorum.lean", "pruebas/diagnostico.py",
           "demo/demo_publica.py", "demo/test_demo.py"],
    "B3": ["docs/puente.mjs", "docs/anclas.mjs", "contratos/review.schema.json", "pruebas/puente.test.mjs",
           "docs/tiempo.mjs", "pruebas/tiempo.test.mjs"],
    "B4": ["docs/casos.mjs", "pruebas/casos.test.mjs"],
    "B5": ["docs/mapa.mjs", "pruebas/mapa.test.mjs"],
    "B6": ["conjeturas/conjeturas.py", "conjeturas/test_conjeturas.py", "conjeturas/resultado.json",
           "pruebas/recuento.py"],
    "B7": ["docs/segmentos.mjs", "docs/fuente.mjs", "docs/ejemplo.pdf", "pruebas/segmentos.test.mjs",
           "docs/pdfjs/pdf.min.mjs", "docs/pdfjs/pdf.worker.min.mjs", "docs/pdfjs/LICENSE",
           "pruebas/lector.test.mjs"],
    "B8": ["docs/index.html", "docs/estilo.css", "docs/app.mjs", "docs/expediente.mjs", "docs/signo.svg",
           "docs/casos.css", "docs/recorrido.mjs", "docs/recorrido.css",
           "pruebas/navegador.py", "plan/derivacion-v1.json", "docs/base-lean.txt", "docs/derivacion.mjs",
           "pruebas/derivacion.test.mjs", "pruebas/instancia.py", "pruebas/generar_caso.mjs",
           "comprobar_caso.py", "docs/derivacion-ui.mjs", "docs/derivacion.css",
           "ejemplos/derivacion/solicitud.json", "ejemplos/derivacion/instancia.lean",
           "ejemplos/derivacion/resultado.json"],
}


def sin_duplicados(pares):
    datos = {}
    for k, valor in pares:
        if k in datos:
            raise ValueError("Clave duplicada")
        datos[k] = valor
    return datos


def plan_esperado():
    origen = (RAIZ / PLAN).read_bytes()
    if hashlib.sha256(origen).hexdigest() != SELLO:
        raise ValueError("El plan difiere de la versión fijada. Documentar y revisar una nueva versión.")
    return json.loads(origen.decode("utf8"), object_pairs_hook=sin_duplicados)


def validar(plan):
    if plan != plan_esperado():
        raise ValueError("Contrato alterado")
    vistos = []
    for t in plan["etapas"]:
        if (t["id"] in vistos or not set(t["requiere"]).issubset(vistos)
                or bool(vistos) != bool(t["requiere"])):
            raise ValueError("Referencias, ciclo o raíz incorrectos")
        vistos.append(t["id"])
    if vistos != list(ARCHIVOS):
        raise ValueError("El catálogo de pruebas no corresponde a este plan")


def impedimentos(plan, identificador, estados):
    for etapa in plan["etapas"]:
        if etapa["id"] == identificador:
            return [p for p in etapa["requiere"] if estados.get(p) != "verde"]
    raise ValueError("Etapa desconocida")


def huella(raiz, nombres, padres):
    if not nombres or len(set(nombres)) != len(nombres):
        raise ValueError("Conjunto de entradas vacío o duplicado")
    ficheros = {}
    for n in sorted(nombres):
        ruta = (raiz / n).resolve(strict=True)
        if ruta.relative_to(raiz.resolve()).as_posix() != n or not ruta.is_file():
            raise ValueError("Archivo ajeno o indirecto")
        ficheros[n] = hashlib.sha256(ruta.read_bytes()).hexdigest()
    sello = json.dumps([padres, ficheros], sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(sello.encode("utf8")).hexdigest()


def version_lean(texto):
    m = re.match(r"Lean \(version (4\.24\.0|4\.37\.1)(?=[,)])", texto)
    if not m:
        raise ValueError("Versión de Lean ausente o distinta del protocolo")
    return m[1]


def entradas(codigo):
    nombres = ARCHIVOS[codigo].copy()
    if codigo == "B7":
        nombres.extend(p.relative_to(RAIZ).as_posix() for p in
                       (RAIZ/"docs/pdfjs/standard_fonts").glob("*") if p.is_file())
    return nombres


def completo(plan, filas):
    """Recalcula integridad de las entradas. La comprobación de pruebas requiere ejecutar el CLI."""
    validar(plan)
    if [f.get("id") for f in filas] != list(ARCHIVOS):
        return False
    firmas = {}
    for t, f in zip(plan["etapas"], filas):
        codigo = t["id"]
        if (f.get("estado") != "verde" or f.get("bloqueada_por") != []
                or type(f.get("controles")) is not int or f["controles"] <= 0):
            return False
        try:
            sello = huella(RAIZ, entradas(codigo), {p:firmas[p] for p in t["requiere"]})
        except (ValueError, OSError):
            return False
        if sello != f.get("sha256"):
            return False
        firmas[codigo] = sello
    return True


def mandatos(lean):
    nodo = shutil.which("node") or "node"
    def node_test(x):
        return [nodo, "--test", "--test-reporter=tap", "pruebas/" + x + ".test.mjs"]
    return {
        "B0": [PY+["pruebas/etapas.py"]],
        "B1": [PY+["pruebas/nucleo.py", lean]],
        "B2": [PY+["pruebas/activacion.py", lean], PY+["pruebas/diagnostico.py", lean],
               PY+["-m", "unittest", "discover", "-s", "demo"]],
        "B3": [node_test("puente"),node_test("tiempo")],
        "B4": [node_test("casos")],
        "B5": [node_test("mapa")],
        "B6": [PY+["-m","unittest","discover","-s","conjeturas"], PY+["pruebas/recuento.py"]],
        "B7": [node_test("segmentos"), node_test("lector")],
        "B8": [node_test("derivacion"), PY+["pruebas/instancia.py",lean], PY+["pruebas/navegador.py"]],
    }


def comprobar_orden(orden):
    resultado = subprocess.run(orden, cwd=RAIZ, capture_output=True, encoding="utf8",
                               errors="replace", timeout=540,
                               env={**os.environ, "PYTHONUTF8":"1", "PYTHONDONTWRITEBYTECODE":"1",
                                    "PYTHONIOENCODING":"utf8", "PYTHONOPTIMIZE":"", "PYTHONPATH":""})
    texto = resultado.stdout + resultado.stderr
    n = 1
    if "--test" in orden:
        c = re.search(r"^# pass (\d+)\s*$", texto, re.M)
        n = int(c[1]) if c and not re.search(r"^# (?:fail|cancelled|skipped|todo) [1-9]",texto,re.M) else 0
    elif "unittest" in orden or orden[-1].endswith("etapas.py"):
        c = re.search(r"Ran (\d+) tests? in ", texto)
        n = int(c[1]) if c and re.search(r"^OK\s*$", texto, re.M) else 0
    if resultado.returncode or not n or not texto.strip():
        print(texto[-1300:], file=sys.stderr)
        raise RuntimeError("Algún control falló, fue omitido o no produjo evidencia")
    return n


def fila_etapa(paso, faltan):
    return {**paso, "estado":"bloqueado", "bloqueada_por":faltan,
            "sha256":None, "controles":0}


def verificar(plan, opciones):
    validar(plan)
    comandos = mandatos(opciones.lean)
    objetivo = set()
    def incluir(codigo):
        if codigo not in objetivo:
            objetivo.add(codigo)
            for antes in impedimentos(plan, codigo, {}):
                incluir(antes)
    if opciones.hasta:
        incluir(opciones.hasta)
    else:
        objetivo.update(ARCHIVOS)
    filas, estados, firmas = [], {}, {}
    version = None
    for t in plan["etapas"]:
        codigo = t["id"]
        if codigo not in objetivo:
            continue
        faltan = impedimentos(plan, codigo, estados)
        f = fila_etapa(t,faltan)
        if not faltan:
            try:
                nombres = entradas(codigo)
                if codigo == "B1":
                    version = version_lean(subprocess.run([opciones.lean,"--version"],capture_output=True,
                                            text=True,timeout=30).stdout)
                padres = {p: firmas[p] for p in t["requiere"]}
                antes = huella(RAIZ,nombres,padres)
                total = sum(comprobar_orden(cmd) for cmd in comandos[codigo])
                if not total or antes != huella(RAIZ,nombres,padres):
                    raise RuntimeError("Las entradas cambiaron durante las pruebas")
                f.update(estado="verde", sha256=antes, controles=total)
                firmas[codigo] = antes
            except (OSError, RuntimeError, subprocess.TimeoutExpired, ValueError) as error:
                f["estado"] = "rojo"
                print(codigo, error, file=sys.stderr)
        filas.append(f)
        estados[codigo] = f["estado"]
        print(codigo, f["estado"], t["titulo"], ", ".join(faltan), flush=True)
    return {"protocolo":plan["protocolo"], "plan_sha256":SELLO, "lean":version,
            "tecnica_completa":completo(plan,filas), "validacion_juridica":"pendiente",
            "etapas":filas}


def main():
    if not __debug__:
        raise SystemExit("Ejecutar sin optimización de Python")
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--lean", default=shutil.which("lean") or "lean")
    g = p.add_mutually_exclusive_group()
    g.add_argument("--hasta",choices=list(ARCHIVOS))
    g.add_argument("--emitir",action="store_true",help="Guarda el resultado completo, también si hay fallos")
    g.add_argument("--comprobar",action="store_true",help="Repite y coteja con el resultado publicado")
    opciones = p.parse_args()
    recibo = verificar(plan_esperado(),opciones)
    ruta = RAIZ / RECIBO
    if opciones.emitir:
        ruta.parent.mkdir(exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=ruta.parent,delete=False) as f:
            f.write((json.dumps(recibo,ensure_ascii=False,indent=2)+"\n").encode("utf8"))
        os.replace(f.name,ruta)
    if opciones.comprobar:
        anterior = json.loads(ruta.read_text(encoding="utf8"),object_pairs_hook=sin_duplicados)
        if recibo != anterior:
            raise SystemExit("Diferencia con la evidencia publicada. Revise los cambios antes de continuar.")
    if opciones.hasta:
        return int(any(f["estado"] != "verde" for f in recibo["etapas"]))
    return int(not recibo["tecnica_completa"])


if __name__ == "__main__":
    sys.exit(main())
