"""Comprueba dos reglas opuestas para el mismo acto y cinco dimensiones de activación."""
from itertools import product
from pathlib import Path
import re
import subprocess
import sys
import tempfile

RAIZ = Path(__file__).resolve().parents[1]
if not __debug__:
    raise SystemExit("Ejecutar sin optimización")
lean = sys.argv[1] if len(sys.argv) > 1 else "lean"
origen = (RAIZ / "formal/Activacion.lean").read_text(encoding="utf8")
assert not re.search(r"\b(sorry|admit|axiom|unsafe|partial|extern|native_decide|run_cmd)\b", origen)
nucleo = (RAIZ / "formal/Nucleo.lean").read_text(encoding="utf8")
assert origen.startswith("import Nucleo\n")
base = nucleo + "\n" + origen.removeprefix("import Nucleo\n") + "\nopen LexLean.Nucleo LexLean.Activacion\n"
nombres = ["resolver", "activacionExacta","cambiosNecesarios","ceroSiActiva","sinPrelacion","vinculoInsuficiente",
           "ganaSoloActiva","pierdeSoloActiva","intercambiar","oposicionPendiente","soloMismaClave","prioridadVinculada","faltaVinculo","conflictoSinPreferencia"]
ejemplos = ["#print axioms "+x for x in nombres]
ejemplos.extend([
    'def k : Clave := ⟨"RD","edición 1","enviar","A","ayer","acto permitido"⟩',
    'def k2 : Clave := {k with version := "edición 2"}',
    'def a : Regla := ⟨"a",k,true,objetivo⟩',
    'def b : Regla := ⟨"b",k,false,objetivo⟩',
    'def v : Vinculo := ⟨"a","b",k,⟨"fuente",1,"artículo"⟩,objetivo,.afirmada,.negada⟩',
    'example : confrontar a b v = some .afirmada := by decide',
    'example : confrontar a {b with clave := k2} v = none := by decide',
    'example : confrontar a {b with id := "a"} v = none := by decide',
    'example : confrontar a {b with aFavor := true} v = none := by decide',
    'example : confrontar a b {v with clave := k2} = some .conflicto := by decide',
    'example : confrontar a b {v with primera := "otra"} = some .conflicto := by decide',
    'example : confrontar a b {v with fundamento := ⟨"fuente",0,"artículo"⟩} = some .conflicto := by decide',
    'example : confrontar a b {v with condiciones := {objetivo with alcance := .sinDato}} = some .conflicto := by decide',
    'example : confrontar a {b with condiciones := {objetivo with vigencia := .negada}} {v with inversa := .afirmada} = some .afirmada := by decide',
])
valores = ("afirmada","negada","sinDato","conflicto")
ideal = ["afirmada"]*4+["negada"]
for x in product(valores,repeat=5):
    if "conflicto" in x:
        esperado = "conflicto"
    elif "negada" in x[:4] or x[-1]=="afirmada":
        esperado = "descartada"
    elif "sinDato" in x:
        esperado = "pendiente"
    else:
        esperado = "activa"
    costo = sum(a != b for a,b in zip(x,ideal))
    texto = "⟨"+", ".join("."+v for v in x)+"⟩"
    ejemplos.append(f"example : activar {texto} = .{esperado} ∧ distancia {texto} objetivo = {costo} := by decide")

for a,b,p in product(("activa","descartada","conflicto","pendiente"),
                     ("activa","descartada","conflicto","pendiente"),
                     ("primera","segunda","ninguna","ciclo")):
    if "conflicto" in (a,b):
        r="conflicto"
    elif "pendiente" in (a,b):
        r="sinDato"
    elif a==b=="activa":
        r = {"primera":"afirmada","segunda":"negada"}.get(p,"conflicto")
    elif a==b=="descartada":
        r="sinDato"
    else:
        r="afirmada" if a=="activa" else "negada"
    ejemplos.append(f"example : resolver .{a} .{b} .{p} = .{r} := by decide")

def ejecutar(ruta, texto):
    ruta.write_text(texto,encoding="utf8")
    return subprocess.run([lean, "-j1", ruta],capture_output=True,encoding="utf8",errors="replace",timeout=270)

with tempfile.TemporaryDirectory() as tmp:
    archivo=Path(tmp)/"Verificacion.lean"
    positivo = ejecutar(archivo,base+"\n".join(ejemplos)+"\n")
    out=positivo.stdout+positivo.stderr
    assert not positivo.returncode and "sorryAx" not in out and "warning:" not in out, out[:1800]
    assert out.count("depends on axioms:")+out.count("does not depend on any axioms")==len(nombres)
    assert "'LexLean.Activacion.resolver' does not depend on any axioms" in out
    for deps in re.findall(r"depends on axioms:\s*\[([^\]]*)\]",out):
        assert {x.strip() for x in deps.split(",")} <= {"propext","Quot.sound","Classical.choice"}
    negativos = [
        "activar { objetivo with excepcion := .sinDato } = .activa",
        "resolver .activa .activa .ninguna = .afirmada",
        "resolver .descartada .activa .primera = .afirmada",
        "distancia { objetivo with supuesto := .negada, vigencia := .sinDato } objetivo = 1",
        "prelacion .sinDato .negada = .primera",
        'confrontar a b {v with segunda := "c"} = some .afirmada',
    ]
    mala=ejecutar(archivo,base+"\n".join(ejemplos[len(nombres):len(nombres)+5])+"\n"+"\n".join("example : "+s+" := by decide" for s in negativos)+"\n")
    assert mala.returncode and mala.stdout.count("error") == len(negativos), mala.stdout[:900]
    motivos = re.split(r"error(?:\([^\n]+?\))?:",mala.stdout)[1:]
    assert len(motivos)==len(negativos) and all("decide" in x and "is false" in x for x in motivos), mala.stdout[:900]
print("13 propiedades, 1024 activaciones, 64 pares, 9 comprobaciones de identidad y 6 controles rechazados")
