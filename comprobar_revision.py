"""Cotejar un recibo. Solo se ejecuta Lean regenerado desde código local de confianza."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

from comprobar_caso import _lean, leer
from verificar import RAIZ, version_lean

MAX=200000


def datos(raw):
    if len(raw)>MAX:
        raise ValueError("La revisión supera el límite de lectura.")
    obj=leer(raw)
    if type(obj) is not dict:
        raise ValueError("Objeto JSON esperado.")
    return obj


def leer_ruta(path):
    with path.open("rb") as f:
        return datos(f.read(MAX+1))


def canon(x):
    return json.dumps(x,ensure_ascii=False,separators=(",",":"),allow_nan=False,sort_keys=True).encode("utf8")


def generar(entrada):
    """Node solo recibe la solicitud. Nunca se confía en el código que se ofrece en ella."""
    raw=canon(entrada)
    if len(raw)>MAX or type(entrada) is not dict:
        raise ValueError("Solicitud inválida.")
    entorno={k:v for k,v in os.environ.items() if k not in ("NODE_OPTIONS","NODE_PATH")}
    result=subprocess.run([shutil.which("node") or "node",str(RAIZ/"pruebas/generar_revision.mjs")],
        cwd=RAIZ,input=raw,capture_output=True,timeout=40,env=entorno)
    if result.returncode:
        raise ValueError("No se reprodujo la solicitud con el catálogo local. Comprueba el perfil y el documento.")
    pieza=datos(result.stdout)
    if set(pieza)!={"recibo","lean"} or canon(pieza["recibo"]["request"])!=raw:
        raise ValueError("El intercambio alteró una entrada.")
    return pieza


def cotejar_pdf(pdf,esperado):
    h=hashlib.sha256()
    with pdf.open("rb") as f:
        for i,bloque in enumerate(iter(lambda:f.read(1024*1024),b"")):
            if i>=70:
                raise ValueError("El PDF supera el límite del lector.")
            h.update(bloque)
    if h.hexdigest()!=esperado:
        raise ValueError("El PDF no coincide con la huella del recibo.")


def auditar(texto,lean,version):
    # Mismas proposiciones y términos, con nombres locales para inspeccionar dependencias.
    nombres=["evaluacion","pila","abstencion","recuperacion","repeticion"]
    lineas=texto.splitlines()
    indices=[i for i,s in enumerate(lineas) if s.startswith("example : ")]
    if len(indices)!=len(nombres):
        raise ValueError("Debe haber cinco objetivos de revisión.")
    for i,n in zip(indices,nombres):
        lineas[i]=lineas[i].replace("example : ","theorem ver_"+n+" : ",1)
    lineas.extend("#print axioms ver_"+n for n in nombres)
    proc=_lean(lean,"\n".join(lineas)+"\n")
    mensajes=(proc.stdout+proc.stderr).strip().splitlines()
    if proc.returncode or len(mensajes)!=len(nombres):
        raise ValueError("Lean rechazó la revisión o produjo un informe inesperado.")
    deps={}
    for n,linea in zip(nombres,mensajes):
        prefijo=f"'ver_{n}' "
        if linea==prefijo+"does not depend on any axioms":
            deps[n]=[]
        elif version=="4.37.1" and linea==prefijo+"depends on axioms: [propext, Classical.choice]":
            deps[n]=["propext","Classical.choice"]
        else:
            raise ValueError("Las dependencias formales difieren del perfil permitido.")
    return deps


def comprobar(ruta,lean,instancia=None,original=None,pdf=None):
    recibido=leer_ruta(ruta)
    if "request" not in recibido:
        raise ValueError("Falta la solicitud.")
    entrada=leer_ruta(original) if original else recibido["request"]
    if canon(entrada)!=canon(recibido["request"]):
        raise ValueError("La solicitud conservada difiere de la incluida en el recibo.")
    if pdf:
        cotejar_pdf(pdf,entrada["documento"]["sha256"])
    pieza=generar(entrada)
    if canon(pieza["recibo"])!=canon(recibido):
        raise ValueError("La revisión completa no coincide con la regeneración local.")
    if instancia:
        with instancia.open("rb") as f:
            if f.read(MAX+1)!=pieza["lean"].encode("utf8"):
                raise ValueError("El archivo Lean difiere de la regeneración local.")
    proc=subprocess.run([lean,"--version"],capture_output=True,encoding="utf8",timeout=15)
    if proc.returncode:
        raise ValueError("No se identificó el compilador.")
    version=version_lean(proc.stdout)
    r=_lean(lean,pieza["lean"])
    if r.returncode or (r.stdout+r.stderr).strip():
        raise ValueError("Lean rechazó el fichero regenerado o emitió un mensaje inesperado.")
    deps=auditar(pieza["lean"],lean,version)
    return dict(origin_id=recibido["origin_id"],version_lean=version,comprobadas=len(deps),axiomas=deps,
                articulo=recibido["locator"]["article"],pdf_cotejado=pdf is not None,
                solicitud_cotejada=original is not None,lean_cotejado=instancia is not None,
                model_result=recibido["model_result"],decision="abstain",admitted=False,
                binding=False,proof_ref=None)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("recibo",type=Path)
    p.add_argument("--instancia",type=Path,help="Descarga Lean para comparación byte a byte")
    p.add_argument("--solicitud",type=Path,help="Entrada conservada por separado")
    p.add_argument("--pdf",type=Path,help="PDF para cotejo de bytes por SHA-256")
    p.add_argument("--lean",default=shutil.which("lean") or "lean")
    a=p.parse_args()
    try:
        v=comprobar(a.recibo,a.lean,a.instancia,a.solicitud,a.pdf)
        print(json.dumps(v,ensure_ascii=False,indent=2))
    except (ValueError,TypeError,KeyError,UnicodeError,RecursionError,OverflowError,
            OSError,subprocess.SubprocessError) as e:
        print("No verificado.",str(e) if type(e) is ValueError else "Comprueba archivos, formato, Node y Lean.",file=sys.stderr)
        return 1
    return 0


if __name__=="__main__":
    sys.exit(main())
