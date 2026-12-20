"""Control de las pruebas particulares. Solo usa expedientes sintéticos."""
import copy
import hashlib
import json
import sys
import tempfile
from pathlib import Path

if not __debug__:
    raise SystemExit("Ejecutar sin optimización")
raiz = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(raiz))
import comprobar_caso as cli

lean = sys.argv[1]
contrato = (raiz/"plan/derivacion-v1.json").read_bytes()
assert hashlib.sha256(contrato).hexdigest() == "17a0f94da0eec94e5691ef06cd2a639e9cfb146c9636ba7f353fa4815b87b2d4"
libre = "'LexLean.Instancia.t' does not depend on any axioms"
clasico = "'LexLean.Instancia.t' depends on axioms: [propext, Classical.choice]"
assert cli.auditar(["t"], libre, "4.24.0") == {"t":[]}
assert cli.auditar(["t"], clasico, "4.37.1") == {"t":["propext","Classical.choice"]}
for ed, informe in [("4.24.0",clasico), ("4.37.1",clasico.replace("propext","sorryAx")),
                    ("4.37.1",libre+"\n"+libre), ("4.37.1",libre+"\nwarning"),
                    ("4.37.1",clasico.replace("Instancia.t","Instancia.s")),
                    ("4.37.1",clasico.replace("Classical.choice","propext")),
                    ("4.37.1",clasico.replace("Classical.choice","Quot.sound")),
                    ("4.37.1",""), ("4.25.0",libre)]:
    try:
        cli.auditar(["t"], informe, ed)
    except ValueError:
        continue
    raise AssertionError("Se aceptó una dependencia o edición imprevista")

original = cli.ejemplo()
s = original["entrada"]
ejemplo = raiz/"ejemplos"/"derivacion"
assert cli.leer((ejemplo/"solicitud.json").read_bytes()) == s
cli.cotejar(ejemplo/"instancia.lean",original)
recibo = cli.leer((ejemplo/"resultado.json").read_bytes())
assert recibo["lean"] == "4.24.0" and not any(recibo["axiomas"].values())
assert set(recibo["axiomas"]) == set(recibo["teoremas"])
assert original["estado"] == "preparada" and not original["verificada"] and not original["vinculante"]
assert cli.generar(s) == original
assert cli.generar(dict(reversed(tuple(s.items()))))["lean"] == original["lean"]
assert original["resultado"] == "negada" and original["minimo"] == 1
assert len(original["tabla"]) == 4 and len(original["alternativas"]) == 2

def rechazo(fn):
    try:
        fn()
    except ValueError:
        return
    raise AssertionError("Se aceptó una entrada ajena al protocolo")

rechazo(lambda: cli.leer(b'{"obj":{"x":1,"x":2}}'))
rechazo(lambda: cli.leer(b'{"x":NaN}'))
rechazo(lambda: cli.leer(b'{"x":1e999}'))
rechazo(lambda: cli.leer(b'{"x":9007199254740992}'))
rechazo(lambda: cli.generar({**s, "schema":"ajeno"}))
rechazo(lambda: cli.generar({**s, "archivo":"oculto.lean"}))
with tempfile.TemporaryDirectory() as zona:
    archivo = Path(zona)/"caso.lean"
    archivo.write_bytes(original["lean"].encode("utf8"))
    cli.cotejar(archivo, original)
    archivo.write_bytes(archivo.read_bytes()+b"\n-- cambio de un tercero")
    rechazo(lambda: cli.cotejar(archivo, original))

sin = copy.deepcopy(s)
sin["vinculo"] = None
sin["caso"]["reglas"][1]["superiores"] = []
nunca = copy.deepcopy(sin)
nunca["caso"]["reglas"][0]["excepciones"] = []
doble = copy.deepcopy(s)
for r in doble["caso"]["reglas"][:2]:
    r.update(requiere=["H_AVISO","H_EXCEPCION"], excepciones=[])
doble["caso"]["hechos"][0].update(valoracion="refutado",motivo="E2 prevalece sobre E1 y E3.")
cuatro = copy.deepcopy(s)
p, a = cuatro["caso"]["reglas"][:2]
p.update(superiores=[a["id"]], rango=2)
a.update(superiores=[],rango=1)
cuatro["vinculo"].update(directa="afirmada",inversa="negada")
for i in range(2):
    h = "H_EXTRA"+str(i)
    e = "E_ADICIONAL"+str(i)
    cuatro["caso"]["hechos"].append(dict(cuatro["caso"]["hechos"][1],id=h,motivo="Se adopta "+e))
    cuatro["caso"]["pruebas"].append(dict(cuatro["caso"]["pruebas"][3],id=e,hecho=h))
    p["excepciones"].append(h)
    a["excepciones"].append(h)

n = total = 0
for datos,inicio,minimo,m in [(s,"negada",1,4),(sin,"conflicto",1,4),(nunca,"conflicto",None,2),
                               (doble,"sinDato",2,4),(cuatro,"afirmada",1,16)]:
    pieza = cli.generar(datos)
    assert pieza["resultado"] == inicio and pieza["minimo"] == minimo and len(pieza["tabla"]) == m
    prueba = cli.comprobar(datos, lean)
    if datos is s:
        if prueba["lean"]=="4.24.0":
            assert recibo==prueba
        else:
            for campo,valor in recibo.items():
                if campo not in ("axiomas","lean"):
                    assert prueba[campo]==valor
    assert prueba["verificada"] and prueba["vinculante"] is False
    assert prueba["huella"] == pieza["huella"] and prueba["escenarios"] == m
    assert len(prueba["teoremas"])>=7 and "fronteraExacta" in prueba["teoremas"]
    assert {"tablaActivacion","prioridadDelPar"} <= set(prueba["teoremas"])
    assert set(prueba["axiomas"]) == set(prueba["teoremas"])
    if prueba["lean"] == "4.24.0":
        assert not any(prueba["axiomas"].values())
    total += len(prueba["teoremas"])
    n += m

# Las mutaciones son constantes locales de ensayo, nunca código aportado en un expediente.
mutaciones = [
    ("resultado false false = some .negada","resultado false false = some .afirmada"),
    ("let h1 : Bool := !b1","let h1 : Bool := b1"),
    ("→ 1 ≤ costo","→ 2 ≤ costo"),
    ("b1 = true ∧ b2 = false","b1 = true ∧ b2 = true"),
    ("| .afirmada => some 1","| .afirmada => none"),
    ("(true, true)","(false, true)"),
    ("prioridad b1 b2 = .segunda","prioridad b1 b2 = .primera"),
]
for ant, nue in mutaciones:
    assert ant in original["lean"]
    mal = cli._lean(lean, original["lean"].replace(ant,nue,1))
    salida = mal.stdout + mal.stderr
    assert mal.returncode and "decide" in salida and "is false" in salida, salida[:800]
print(f"5 derivaciones, {n} filas comprobadas, {total} teoremas de instancia, {len(mutaciones)} mutaciones rechazadas")
