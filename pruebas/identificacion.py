"""Reproduce la identificación de activaciones desde las salidas, sin red ni expedientes privados."""
from hashlib import sha256
from pathlib import Path
from math import comb
import json
import re
import sys

if not __debug__:
    raise SystemExit("Ejecutar sin optimización")
raiz=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(raiz))
import comprobar_caso as cli

plan=(raiz/"plan/identificacion-v1.json").read_bytes()
assert sha256(plan).hexdigest()=="b9b6122b15242a89a1ac3386a04c69ea023fa3c00a90edbddc32e77e813954c2"
from conjeturas.identificacion import medir, calcular, huella_plan, clasificar
assert huella_plan()==sha256(plan).hexdigest()
assert [x["id"] for x in json.loads(plan)["hipotesis"]]==["H1","H2","H3","H4","H5"]
for x in [None,True,"1",[],[None],[-1,0],[1],["0","1"],[0,1,1],{},[0,1,1,None]]:
    try:
        clasificar(x,[0,1],prioridad=True)
    except ValueError:
        continue
    raise AssertionError("Se aceptó una tabla inválida")
for x in [None,True,4,-1,3.0,"1"]:
    try:
        medir(x)
    except ValueError:
        continue
    raise AssertionError("Dominio no autorizado")
assert clasificar([1,1,0,0],[1,0,1,0],prioridad=True)==("negada","afirmada","negada","sinDato")
assert clasificar([1,1,0,0],[1,0,1,0],prioridad=False)==("conflicto","afirmada","negada","sinDato")
observado=calcular()
assert observado==json.loads((raiz/"evidencia/identificacion.json").read_text(encoding="utf8"))
assert observado["plan_sha256"]==huella_plan()
assert [x["n"] for x in observado["recuentos"]]==[0,1,2,3]
for fila in observado["recuentos"]:
    n=fila["n"]
    m=2**n
    assert fila["filas"]==m and fila["pares"]==4**m
    assert fila["tablas_con_prioridad"]==3**m
    assert fila["tablas_sin_prioridad"]==4**m
    assert fila["pares_indistinguibles"]==(6**m-4**m)//2
    hist={int(k):v for k,v in fila["multiplicidades"].items()}
    esperado={2**k:comb(m,k)*2**(m-k) for k in range(m+1)}
    assert hist==esperado and sum(hist.values())==3**m
    assert sum(k*n for k,n in hist.items())==4**m

lean=sys.argv[1] if len(sys.argv)>1 else "lean"
codigo=(raiz/"formal/Identificacion.lean").read_text(encoding="utf8")
assert codigo.startswith("import Activacion\n")
assert not re.search(r"\b(sorry|admit|axiom|extern|partial|native_decide|unsafe|run_cmd)\b",codigo)
base=(raiz/"docs/base-lean.txt").read_text(encoding="utf8")+"\n"+codigo.removeprefix("import Activacion\n")
base+="\nopen LexLean.Nucleo LexLean.Activacion LexLean.Identificacion\n"
nombres=["igualConPrioridad","sinPrioridad","reconstruirConDobleLectura","mismaDistancia",
         "siempreIguales","distintoFundamento","unaFilaDistinta","retirarPreferencia"]
assert re.findall(r"^theorem (\w+)",codigo,re.M)==nombres
r=cli._lean(lean,base+"\n".join("#print axioms "+x for x in nombres)+"\n")
out=r.stdout+r.stderr
assert r.returncode==0,out[:1200]
filas=out.strip().splitlines()
assert len(filas)==len(nombres),out[:600]
for ln,t in zip(filas,nombres):
    prefix="'LexLean.Identificacion."+t+"' "
    assert ln.startswith(prefix),ln
    desc=ln.removeprefix(prefix)
    if desc!="does not depend on any axioms":
        m=re.fullmatch(r"depends on axioms: \[([^\]]+)\]",desc)
        assert m and set(m.group(1).split(", ")) <= {"propext","Classical.choice","Quot.sound"},ln
falsos=[
    "paso true true .segunda = paso false true .segunda → (true : Bool) = false",
    "paso true true .segunda = .afirmada",
    "paso true true .ninguna = paso false false .ninguna",
    "paso true true .ninguna = paso false true .ninguna",
]
r=cli._lean(lean,base+"\n".join("example : "+x+" := by decide" for x in falsos)+"\n")
mensajes=re.split(r"error(?:\([^\n]+?\))?:",r.stdout+r.stderr)[1:]
assert r.returncode and len(mensajes)==len(falsos) and all("decide" in x and "is false" in x for x in mensajes), (r.stdout+r.stderr)[:800]

def comparar(desactivar):
    s1=cli.ejemplo()["entrada"]
    if desactivar:
        s1["vinculo"]=None
        s1["caso"]["reglas"][1]["superiores"]=[]
    s2=json.loads(json.dumps(s1))
    s2["caso"]["reglas"][1]["requiere"].append("H_EXCEPCION")
    s2["revisiones"]["N_INF"]["fundamento"]="Variante del ejercicio que exige la excepción para permitir."
    pares=[cli.generar(x) for x in [s1,s2]]
    a,b=pares
    assert a["huella"]!=b["huella"]
    assert [f["mascara"] for f in a["tabla"]]==list(range(4))
    assert [f["mascara"] for f in b["tabla"]]==list(range(4))
    assert [f["resultado"] for f in a["tabla"]]==(["conflicto"] if desactivar else ["negada"])+["sinDato","afirmada","sinDato"]
    assert [f["resultado"] for f in b["tabla"]]==["negada","sinDato","afirmada","sinDato"]
    assert [m for m in range(4) if a["tabla"][m]["reglas"][0]["estado"]!=b["tabla"][m]["reglas"][0]["estado"]]==[0]
    if not desactivar:
        assert a["minimo"]==b["minimo"]==1
        for k in a["objetivos"]:
            assert a["objetivos"][k]["minimo"]==b["objetivos"][k]["minimo"]
            assert [f["mascara"] for f in a["objetivos"][k]["alternativas"]]==[f["mascara"] for f in b["objetivos"][k]["alternativas"]]
        assert a["tabla"][0]["reglas"][0]["estado"]=="desplazada"
        assert b["tabla"][0]["reglas"][0]["estado"]=="no_aplica"
    for x in pares:
        resultado=cli.comprobar(x["entrada"],lean)
        assert resultado["verificada"] and resultado["vinculante"] is False
        assert resultado["huella"]==x["huella"]
    return [x["huella"] for x in pares]

assert comparar(False)==observado["solicitudes"]["con_prioridad"]
assert comparar(True)==observado["solicitudes"]["sin_prioridad"]
print("Cuatro universos enumerados, ocho teoremas, cuatro afirmaciones falsas rechazadas y cuatro derivaciones comprobadas.")
