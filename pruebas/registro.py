"""Observación, persistencia y recuperación de los cuatro estados por premisa."""
from pathlib import Path
import re
import sys

if not __debug__:
    raise SystemExit("Ejecutar sin optimización")
RAIZ=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(RAIZ))
from comprobar_caso import _lean

def prueba(lean):
    cab=(RAIZ/"formal/ReviewIR.lean").read_bytes()
    cuerpo=(RAIZ/"formal/Registro.lean").read_bytes()
    assert cab==(RAIZ/"docs/base-revision.txt").read_bytes()
    assert cuerpo==(RAIZ/"docs/base-registro.txt").read_bytes()
    assert cuerpo.startswith(b"import ReviewIR\n")
    src=cab.decode()+"\n"+cuerpo.decode().removeprefix("import ReviewIR\n")
    assert not re.search(r"\b(sorry|admit|axiom|unsafe|partial|extern|native_decide|run_cmd)\b",src)
    nombres=re.findall(r"^theorem (\w+)",cuerpo.decode(),re.M)
    esperados={"recuperar_dato","dato_inyectivo","celdas_reversibles","recuperar_declaracion",
        "registro_inyectivo","omision_y_duda","rechaza_ausencia_incoherente","misma_evaluacion"}
    assert set(nombres)==esperados and len(nombres)==len(esperados)
    imprimir="\nopen Lexlean.ReviewIR Lexlean.Registro\n"+"".join("#print axioms Lexlean.Registro."+n+"\n" for n in nombres)
    r=_lean(lean,src+imprimir)
    out=(r.stdout+r.stderr).strip().splitlines()
    assert not r.returncode and len(out)==len(nombres),(r.returncode,out[:8])
    for n,l in zip(nombres,out):
        prefijo="'Lexlean.Registro."+n+"' "
        assert l.startswith(prefijo) and l[len(prefijo):] in (
          "does not depend on any axioms","depends on axioms: [propext]",
          "depends on axioms: [propext, Quot.sound]","depends on axioms: [propext, Classical.choice]",
          "depends on axioms: [propext, Classical.choice, Quot.sound]"),l
    falsos=["comprimir .omitido = comprimir .dudoso",
            "leerDato (false,.yes) = some .si",
            "leerDato (false,.no) = some .no",
            "leerDato (true,.unknown) = some .omitido"]
    neg=src+"\nopen Lexlean.ReviewIR Lexlean.Registro\n"+"\n".join("example : "+s+" := by decide" for s in falsos)
    r=_lean(lean,neg)
    errores=re.split(r"error(?:\([^\n]+?\))?:",r.stdout+r.stderr)[1:]
    assert r.returncode and len(errores)==4 and all("decide" in e and "is false" in e for e in errores),(r.stdout+r.stderr)[:750]
    print("Ocho propiedades del registro y cuatro rechazos correctos.")

if __name__=="__main__":
    prueba(sys.argv[1])
