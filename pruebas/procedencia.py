"""Certifica la réplica de la partición, las cotas generales y las tres obligaciones por clase."""
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

if not __debug__:
    raise SystemExit("Ejecutar sin optimización")
RAIZ=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(RAIZ))
from conjeturas import procedencia as p
from comprobar_caso import _lean, leer
from verificar import version_lean
from pruebas.replica_pdf import tabla

TEOREMAS={
    "Procedencia": [
        "mem_unicos",
        "unicos_nodup",
        "claves_enumera",
        "aplanar_grupos",
        "mem_fibra",
        "fibras_disjuntas",
        "fibra_nodup",
        "mem_aplanar",
        "aplanar_nodup",
        "particion_perm",
        "cero_errores_iff",
        "cuenta_total",
        "cota_fibra",
        "cota_enumerada",
        "cota_aciertos",
        "primero_alcanza_cota",
        "primero_no_abstiene",
        "errores_sin_abstenerse",
        "primero_errores_exactos",
        "colision_abstiene",
        "ambiguedad_abstiene",
        "cota_abstenciones_sin_errores",
        "seguro_sin_errores",
        "seguro_abstiene_iff",
        "seguro_alcanza_cota",
        "seguro_maximo_sin_errores",
        "recuperacion_inyectiva",
        "recuperar_coordenadas"
    ],
    "Suplemento": [
        "recuperador_implica_inyectiva",
        "cota_etiquetas",
        "fibra_le_maximo",
        "maximo_le_iff",
        "maximo_necesario",
        "indice_devuelve_fila",
        "indice_inyectivo",
        "indice_lt_fibra",
        "indice_en_alfabeto",
        "alfabeto_suficiente",
        "alfabeto_necesario",
        "alfabeto_iff",
        "maximo_suficiente",
        "bits_iff",
        "tres_bits_imposibles",
        "cuatro_bits_suficientes",
        "ejemplo_maximo",
        "ejemplo_imposibilidad",
        "ejemplo_suficiencia"
    ]
}
PERMITIDOS={
    "does not depend on any axioms",
    "depends on axioms: [propext]",
    "depends on axioms: [propext, Quot.sound]",
    "depends on axioms: [propext, Classical.choice, Quot.sound]",
}


def auditar(salida,nombres,version):
    lineas=salida.strip().splitlines()
    permitidos=PERMITIDOS.copy()
    if version=="4.37.1":
        permitidos.add("depends on axioms: [propext, Classical.choice]")
    assert version in ("4.24.0","4.37.1") and len(lineas)==len(nombres)>0,salida[:650]
    for linea,nombre in zip(lineas,nombres):
        prefix="'"+nombre+"' "
        assert linea.startswith(prefix) and linea.removeprefix(prefix) in permitidos,linea[:250]


def generales(lean,version):
    with tempfile.TemporaryDirectory() as d:
        entorno={**os.environ,"LEAN_PATH":d}
        for modulo in ("Procedencia","Suplemento","NegativosProcedencia","NegativosSuplemento"):
            file=modulo+".lean"
            src=(RAIZ/"formal"/file).read_text(encoding="utf8")
            assert not re.search(r"\b(sorry|admit|axiom|unsafe|partial|extern|native_decide|run_cmd)\b",src)
            assert not re.search(r"(?m)^#(?!print axioms )",src)
            (Path(d)/file).write_bytes(src.encode())
            proc=subprocess.run([lean,"-j1","-o",modulo+".olean",file],cwd=d,env=entorno,
                capture_output=True,encoding="utf8",errors="replace",timeout=120)
            salida=proc.stdout+proc.stderr
            if modulo.startswith("Negativos"):
                errores=re.split(r"error(?:\([^\n]+?\))?:",salida)[1:]
                assert proc.returncode and "warning:" not in salida
                assert len(errores)==4 and all("decide" in e and "is false" in e for e in errores),salida[:520]
                continue
            nombres=TEOREMAS[modulo]
            espacio="LexLean.Procedencia."+("Suplemento." if modulo=="Suplemento" else "")
            assert re.findall(r"^theorem (\w+)",src,re.M)==nombres
            assert re.findall(r"^#print axioms (\w+)",src,re.M)==nombres
            assert proc.returncode==0,salida[:600]
            auditar(salida,[espacio+k for k in nombres],version)


def tres_por_clase(web,lean,version):
    # Generación desde el módulo local, nunca desde recibos de terceros.
    unicos=list(dict.fromkeys(x["goals"] for x in web))
    assert len(unicos)==66
    partes=[(RAIZ/"formal/ReviewIR.lean").read_text(encoding="utf8"),"open Lexlean.ReviewIR"]
    nombres=[]
    for i,g in enumerate(unicos):
        assert g.count("example : ")==3 and "#" not in g
        for j in range(3):
            nombre=f"revisar_{i}_{j}"
            nombres.append(nombre)
            g=g.replace("example : ","theorem "+nombre+" : ",1)
        partes.append(g)
    partes.extend("#print axioms "+n for n in nombres)
    r=_lean(lean,"\n".join(partes)+"\n")
    out=r.stdout+r.stderr
    assert r.returncode==0,out[:650]
    auditar(out,nombres,version)


def main(lean):
    version=version_lean(subprocess.run([lean,"--version"],capture_output=True,
                         encoding="utf8",check=True,timeout=25).stdout)
    web=p.navegador()
    conteo=p.contrastar(web,p.enumerar())
    assert p.canon(conteo)==p.canon(leer((RAIZ/"evidencia/procedencia.json").read_bytes()))
    assert tabla(web).encode("utf8")== (RAIZ/"evidencia/filas_procedencia.csv").read_bytes()
    generales(lean,version)
    tres_por_clase(web,lean,version)
    print("240 entradas. 66 grupos, 198 objetivos cerrados, 47 teoremas y ocho controles negativos.",version)


if __name__=="__main__":
    main(sys.argv[1])
