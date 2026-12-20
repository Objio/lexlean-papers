"""Regenera el ejemplo o una solicitud local. Solo compila texto producido por la copia local del generador."""
import argparse
import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from verificar import RAIZ, sin_duplicados, version_lean

MAXIMO = 8000000


def rechazar(_):
    raise ValueError("Se requieren valores JSON finitos y números enteros exactos")


def entero(x):
    v = int(x)
    if abs(v) >= 2 ** 53:
        rechazar(x)
    return v


def leer(datos):
    if len(datos) > MAXIMO:
        raise ValueError("El archivo excede el tamaño permitido")
    return json.loads(datos.decode("utf8"), object_pairs_hook=sin_duplicados, parse_int=entero,
                      parse_float=rechazar, parse_constant=rechazar)


def archivo(p):
    with p.open("rb") as f:
        datos = f.read(MAXIMO + 1)
    if len(datos)>MAXIMO:
        raise ValueError("Se excedió el límite de lectura")
    return datos


def _generar(entrada, demo):
    orden = [shutil.which("node") or "node", str(RAIZ/"pruebas/generar_caso.mjs")]
    if demo:
        orden.append("--ejemplo")
    contenido = json.dumps(entrada, ensure_ascii=False, allow_nan=False).encode("utf8")
    entorno = dict(os.environ)
    for k in ["NODE_OPTIONS", "NODE_PATH"]:
        entorno.pop(k, None)
    r = subprocess.run(orden, input=contenido, capture_output=True, cwd=RAIZ, env=entorno, timeout=45)
    if r.returncode != 0:
        raise ValueError("No se pudo ejecutar el generador local. Comprueba la plantilla y la versión de Node.")
    resultado = json.loads(r.stdout.decode("utf8"), object_pairs_hook=sin_duplicados)
    if resultado["estado"] != "preparada":
        raise ValueError(resultado["razon"])
    if not demo and resultado["entrada"] != entrada:
        raise ValueError("La entrada se alteró en el intercambio")
    return resultado


def ejemplo():
    return _generar(None, True)


def generar(entrada):
    return _generar(entrada, False)


def cotejar(ruta, pieza):
    if archivo(ruta) != pieza["lean"].encode("utf8"):
        raise ValueError("El archivo ofrecido no coincide byte a byte con la regeneración. Se detuvo la prueba.")


def _lean(lean, fuente):
    with tempfile.TemporaryDirectory() as zona:
        archivo_local = Path(zona)/"Instancia.lean"
        archivo_local.write_bytes(fuente.encode("utf8"))
        return subprocess.run([lean, archivo_local.name], cwd=zona, capture_output=True, encoding="utf8",
                              errors="replace", timeout=150)


def auditar(teoremas, informe, version):
    """Solo admite las dependencias observadas para cada edición del compilador."""
    lineas = [x.strip() for x in informe.splitlines() if x.strip()]
    if version not in {"4.24.0","4.37.1"} or len(lineas) != len(teoremas) or not teoremas:
        raise ValueError("Informe de axiomas ausente, adicional o de versión desconocida")
    deps = {}
    for nombre, linea in zip(teoremas, lineas):
        prefijo = f"'LexLean.Instancia.{nombre}' "
        if linea == prefijo+"does not depend on any axioms":
            deps[nombre] = []
        elif version == "4.37.1" and linea == prefijo+"depends on axioms: [propext, Classical.choice]":
            deps[nombre] = ["propext","Classical.choice"]
        else:
            raise ValueError("Dependencia o mensaje de Lean fuera del perfil permitido")
    return deps


def comprobar(entrada, lean, cotejo=None):
    pieza = generar(entrada)
    if cotejo is not None:
        cotejar(cotejo, pieza)
    version = subprocess.run([lean, "--version"], capture_output=True, encoding="utf8", timeout=25)
    if version.returncode:
        raise ValueError("No se pudo determinar la versión de Lean")
    compilador = version_lean(version.stdout)
    texto = pieza["lean"]
    parte = texto.split("namespace LexLean.Instancia\n", 1)[1]
    teoremas = re.findall(r"^theorem (\w+)", parte, re.M)
    requeridos = {"tablaActivacion","prioridadDelPar","tablaCompleta","resultadoInicial","cotaPorObjetivo","fronteraExacta","objetivosImposibles"}
    requeridos |= {"ningunCambio"} if pieza["minimo"] is None else {"cota","todosLosMinimos","testigo"}
    requeridos |= {"alcanza_"+f["resultado"] for f in pieza["tabla"]}
    if len(teoremas) != len(requeridos) or set(teoremas) != requeridos:
        raise ValueError("Faltan demostraciones o hay duplicados")
    # Cualquier archivo indicado para cotejo queda fuera del proceso Lean. Se ejecuta la regeneración.
    r = _lean(lean, texto)
    if r.returncode:
        raise ValueError("Lean no confirmó todas las proposiciones")
    axiomas = auditar(teoremas, r.stdout + r.stderr, compilador)
    return {"protocolo":pieza["entrada"]["schema"], "huella":pieza["huella"], "lean":compilador,
            "verificada":True, "vinculante":False, "validacion_juridica":"pendiente",
            "alcance":"Implicación de las valoraciones y reglas declaradas para este par.",
            "escenarios":len(pieza["tabla"]), "resultado":pieza["resultado"], "minimo":pieza["minimo"],
            "minimos_por_estado":{k:v["minimo"] for k,v in pieza["objetivos"].items()},
            "teoremas":teoremas, "axiomas":axiomas}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    elegir = p.add_mutually_exclusive_group(required=True)
    elegir.add_argument("solicitud", type=Path, nargs="?", help="JSON de derivación del laboratorio")
    elegir.add_argument("--ejemplo", action="store_true", help="Usar los supuestos sintéticos")
    p.add_argument("--cotejar", type=Path, help="Comprobar coincidencia exacta con el .lean descargado")
    p.add_argument("--lean", default=shutil.which("lean") or "lean")
    args = p.parse_args()
    try:
        s = ejemplo()["entrada"] if args.ejemplo else leer(archivo(args.solicitud))
        print(json.dumps(comprobar(s, args.lean, args.cotejar), ensure_ascii=False, indent=2))
    except (ValueError, OSError, subprocess.TimeoutExpired, RecursionError) as e:
        p.exit(1, (str(e) if isinstance(e, ValueError) and not isinstance(e,UnicodeError) else
                   "Verificación interrumpida. Comprueba los archivos, Node y Lean.")+"\n")


if __name__ == "__main__":
    main()
