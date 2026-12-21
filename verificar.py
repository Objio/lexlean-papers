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
           "pruebas/recuento.py",
           "plan/desempate-v1.json", "formal/Consejo.lean",
           "formal/CosteConsejo.lean", "formal/ConteoConsejo.lean", "formal/GlobalConsejo.lean",
           "conjeturas/consejo.py", "conjeturas/coste_consejo.py",
           "conjeturas/test_consejo.py", "conjeturas/test_coste_consejo.py",
           "evidencia/consejo.json", "evidencia/coste-consejo.json",
           "pruebas/desempate.py", "docs/desempate.mjs",
           "pruebas/desempate.test.mjs", "conjeturas/administracion.py",
           "conjeturas/test_administracion.py", "evidencia/administracion.json"],
    "B7": ["docs/segmentos.mjs", "docs/fuente.mjs", "docs/ejemplo.pdf", "pruebas/segmentos.test.mjs",
           "docs/pdfjs/pdf.min.mjs", "docs/pdfjs/pdf.worker.min.mjs", "docs/pdfjs/LICENSE",
           "pruebas/lector.test.mjs","plan/disposiciones-v1.json","docs/disposiciones.mjs",
           "pruebas/disposiciones.test.mjs","pruebas/complemento.py","pruebas/constitucion.py",
           "pruebas/mutaciones_constitucion.py","pruebas/extraer_disposiciones.py","metodo/disposiciones.md",
           "pruebas/disposiciones_navegador.py","evidencia/disposiciones.json","docs/remisiones.mjs","pruebas/remisiones.test.mjs"],
    "B8": ["docs/index.html", "docs/estilo.css", "docs/app.mjs", "docs/expediente.mjs", "docs/signo.svg",
           "docs/casos.css", "docs/recorrido.mjs", "docs/recorrido.css",
           "pruebas/navegador.py", "plan/derivacion-v1.json", "docs/base-lean.txt", "docs/derivacion.mjs",
           "pruebas/derivacion.test.mjs", "pruebas/instancia.py", "pruebas/generar_caso.mjs",
           "comprobar_caso.py", "docs/derivacion-ui.mjs", "docs/derivacion.css",
           "ejemplos/derivacion/solicitud.json", "ejemplos/derivacion/instancia.lean",
           "ejemplos/derivacion/resultado.json",
           "plan/identificacion-v1.json", "formal/Identificacion.lean",
           "conjeturas/identificacion.py", "evidencia/identificacion.json",
           "plan/procedencia-v1.json", "formal/Procedencia.lean",
           "formal/NegativosProcedencia.lean", "formal/Suplemento.lean",
           "formal/NegativosSuplemento.lean", "docs/revision.mjs",
           "docs/revision-ui.mjs", "docs/revision.css",
           "docs/base-revision.txt", "docs/censo.mjs",
           "pruebas/revision.test.mjs", "pruebas/censo.test.mjs",
           "pruebas/generar_revision.mjs", "pruebas/descarga_revision.py",
           "pruebas/revision_navegador.py", "pruebas/procedencia.py",
           "comprobar_revision.py", "ejemplos/revision/solicitud.json",
           "conjeturas/procedencia.py", "evidencia/procedencia.json",
           "metodo/procedencia.md", "docs/base-registro.txt",
           "formal/Registro.lean", "pruebas/registro.py",
           "formal/CanonicoBase.lean", "formal/CanonicoFibra.lean", "formal/Canonico.lean",
           "pruebas/canonico.py",
           "pruebas/contraste_procedencia.py", "pruebas/censo.mjs",
           "pruebas/lote.mjs", "pruebas/replica_pdf.py",
           "pruebas/tabla_procedencia.py", "evidencia/filas_procedencia.csv",
           "evidencia/revision_pdf.json",
           "pruebas/identificacion.py", "pruebas/serie.py",
           "docs/conocimiento.json", "docs/indice.mjs",
           "docs/indice.css", "docs/desempate.css",
           "metodo/guia.json", "catalogar.py",
           "INDICE.md", "metodo/identificacion.md",
           "pruebas/edicion.py", "pruebas/calibracion.py",
           "papers/serie/potencia/simulador.py", "papers/serie/potencia/plan_calibracion_p5_v1.json",
           "papers/serie/potencia/calibrar.py", "papers/serie/potencia/training_p5.json",
           "papers/serie/potencia/validation_p5.json", "test_serie_calibracion.py",
           "test_serie_potencia.py", "pruebas/estadistica/test_control.py",
           "pruebas/estadistica/test_agregados.py", "pruebas/piloto.py",
           "pruebas/estadistica/agregados_p5.py", "pruebas/estadistica/control_p5.py",
           "papers/serie/potencia/curva.json", "README.md",
           "papers/serie/potencia/contraste_candidato.py", "test_serie_candidato_resultado.py",
           "test_serie_cotejo_analitico.py", "papers/serie/potencia/plan_candidato.json",
           "papers/serie/potencia/candidato.py", "papers/serie/potencia/presupuesto.py",
           "papers/serie/potencia/resultado_candidato.json", "test_serie_candidato.py",
           "papers/serie/potencia/cotejo_analitico.py", "metodo/seleccion.md",
           "pruebas/ensayo/control_ensayo.py", "pruebas/ensayo/test_ensayo.py",
           "pruebas/ensayo/datos_sinteticos.json", "metodo/ensayo.md",
           "metodo/contribuciones.json", "AUTORIA.md",
           "evidencia/README.md", "PROGRAMA.md",
           "metodo/desempate.md", "metodo/administracion.md",
           "metodo/calibracion.md", "papers/P1.md",
           "papers/P1.pdf", "papers/P2.md",
           "papers/P2.pdf", "papers/P3.md",
           "papers/P3.pdf", "papers/P4.md",
           "papers/P4.pdf", "papers/P5.md",
           "papers/P5.pdf", "demo/ejemplo_umbral.json",
           "evidencia/literatura/alcance.md", "evidencia/literatura/fichas.csv",
           "evidencia/literatura/rubrica.md", "evidencia/literatura/clasificacion.csv",
           "evidencia/corpus/resumen.json", "metodo/puente.md",
           "evidencia/constitucion-2024.json", "metodo/tiempo.md",
           "metodo/expedientes.md", "metodo/derivacion.md",
           "pruebas/mutaciones_constitucion.py", "demo/ejemplo_falta.json",
           "evidencia/potencia/ejemplo_analitico.csv"],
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


def ejecutable(nombre):
    """Admite un comando del PATH o un binario indicado de forma explícita."""
    ruta = shutil.which(nombre)
    return str(Path(ruta).absolute()) if ruta else nombre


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
        "B6": [PY+["-m","unittest","discover","-s","conjeturas"], PY+["pruebas/recuento.py"],
               PY+["pruebas/desempate.py",lean],node_test("desempate")],
        "B7": [node_test("segmentos"), node_test("lector"), node_test("disposiciones"),node_test("remisiones"),
               PY+["-m","unittest","pruebas.complemento"]],
        "B8": [node_test("revision"), node_test("censo"),
               PY+["-m","unittest","pruebas.contraste_procedencia","pruebas.tabla_procedencia"],
               PY+["pruebas/procedencia.py",lean], PY+["pruebas/registro.py",lean],
               PY+["pruebas/canonico.py",lean],
               PY+["pruebas/descarga_revision.py",lean], PY+["pruebas/revision_navegador.py"],
               node_test("derivacion"), PY+["pruebas/instancia.py",lean],
               PY+["pruebas/identificacion.py",lean], PY+["pruebas/edicion.py"],
               PY+["pruebas/serie.py"], PY+["pruebas/calibracion.py"],
               PY+["-m","unittest","discover","-s","pruebas/estadistica"],
               PY+["-m","unittest","discover","-s","pruebas/ensayo"],
               PY+["-m","unittest","test_serie_candidato_resultado"], PY+["pruebas/navegador.py"]],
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
    opciones.lean = ejecutable(opciones.lean)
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
