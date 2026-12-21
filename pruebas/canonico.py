"""Cotejo de filas con Lean. Las cadenas y el cálculo de los grupos se contrastan fuera del núcleo."""
from collections import Counter, defaultdict
import csv
import hashlib
import io
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

if not __debug__:
    raise SystemExit("Ejecutar sin optimización")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from conjeturas import procedencia as p
from pruebas import replica_pdf


def coordenadas(filas, datos):
    assert len(filas) == len(datos) == 240
    clases = defaultdict(list)
    for i, (f, dato) in enumerate(zip(filas, datos)):
        assert int(f["fila"]) == i
        texto = dato["goals"]
        assert hashlib.sha256(texto.encode()).hexdigest() == f["objetivos_sha256"]
        clases[texto].append(i)
    assert len(clases) == 66
    grupos = sorted(clases.values(), key=lambda g: (len(g), g[0]))
    mapa = {}
    usados = set()
    for k, grupo in enumerate(grupos):
        etiquetas = {int(filas[i]["grupo"]) for i in grupo}
        assert len(etiquetas) == 1 and not usados.intersection(etiquetas)
        usados.update(etiquetas)
        for j, i in enumerate(grupo):
            f = filas[i]
            assert (int(f["posicion"]), int(f["tamano"])) == (j, len(grupo))
            mapa[i] = (k, j)
    assert set(mapa) == set(range(240)) and len(set(mapa.values())) == 240
    assert usados == set(range(66))
    assert Counter(map(len, grupos)) == {1: 8, 2: 24, 4: 24, 8: 9, 16: 1}
    return sorted(mapa.values())


def fuente(filas):
    # Sólo se interpolan números naturales generados localmente.
    valores = ", ".join(f"({k}, {j})" for k, j in filas)
    return ("import Canonico\nopen CensoCanonico\n"
            "set_option maxRecDepth 4096 in\nset_option maxHeartbeats 1000000 in\n"
            f"theorem tabla_coincide : censo histogramaA = [{valores}] := by rfl\n")


def comprobar(lean):
    datos = p.navegador()
    contenido = (ROOT/"evidencia/filas_procedencia.csv").read_bytes()
    assert contenido == replica_pdf.tabla(datos).encode()
    filas = list(csv.DictReader(io.StringIO(contenido.decode())))
    orden = coordenadas(filas, datos)
    incorrectas = [dict(f) for f in filas]
    incorrectas[0]["posicion"] = '250'
    try:
        coordenadas(incorrectas, datos)
    except AssertionError:
        pass
    else:
        raise AssertionError("Se aceptó una posición imposible")
    lean = str(Path(shutil.which(lean) or lean).absolute())
    with tempfile.TemporaryDirectory(prefix="censo-") as tmp:
        base = Path(tmp)
        env = {**os.environ, "LEAN_PATH": tmp, "LEAN_NUM_THREADS": "1"}

        def compilar(nombre, texto, ok=True):
            (base/(nombre+".lean")).write_bytes(texto.encode())
            cmd = [lean, "-T", "60000", "-o", nombre+".olean", nombre+".lean"]
            proc = subprocess.run(cmd, cwd=tmp, env=env, capture_output=True,
                                  timeout=480, encoding="utf-8", errors="replace")
            salida = proc.stdout + proc.stderr
            if ok:
                assert proc.returncode == 0 and "sorry" not in salida, salida[-1400:]
            else:
                assert proc.returncode and "rfl" in salida and "error" in salida, salida[-500:]
            return salida

        nombres = []
        for modulo in ["Procedencia", "Suplemento", "CanonicoBase", "CanonicoFibra", "Canonico"]:
            texto = (ROOT/"formal"/(modulo+".lean")).read_text(encoding="utf-8")
            assert not re.search(r"\b(sorry|admit|axiom|unsafe|partial|extern|native_decide|run_cmd)\b", texto)
            if modulo.startswith("Canonico"):
                nombres.extend(re.findall(r"^theorem (\w+)", texto, re.M))
            compilar(modulo, texto)
        assert len(set(nombres)) == len(nombres) == 28, nombres
        imprimir = "".join("#print axioms CensoCanonico."+n+"\n" for n in nombres)
        salida = compilar("Cotejo", fuente(orden) + imprimir + "#print axioms tabla_coincide\n")
        lineas = salida.strip().splitlines()
        assert len(lineas) == len(nombres)+1, salida[:400]
        for esperado, linea in zip(["CensoCanonico."+n for n in nombres]+["tabla_coincide"], lineas):
            assert linea.startswith("'"+esperado+"' "), linea
            if "does not depend on any axioms" in linea:
                continue
            axiomas = re.search(r"depends on axioms: \[(.*?)\]$", linea)
            assert axiomas and set(axiomas[1].split(", ")) <= {"propext", "Classical.choice", "Quot.sound"}, linea
        compilar("Falso", fuente([(0, 1)] + orden[1:]), ok=False)
        print("Censo canónico verificado", len(nombres), "teoremas, 240 coordenadas, dos alteraciones rechazadas.")


if __name__ == "__main__":
    comprobar(sys.argv[1] if len(sys.argv) > 1 else "lean")
