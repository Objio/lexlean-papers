"""Prueba local de una descarga del navegador, sin datos de clientes."""
import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile

if not __debug__:
    raise SystemExit("Ejecutar sin optimización")
RAIZ=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(RAIZ))
import comprobar_revision as cli

lean=sys.argv[1]
def invalido(fn):
    try:
        fn()
    except ValueError:
        return
    raise AssertionError("Se admitió una entrada malformada o sustituida")

def wire(x):
    return json.dumps(x,ensure_ascii=False,sort_keys=True,allow_nan=False,separators=(",",":")).encode("utf8")

def main():
    const=json.loads((RAIZ/"ejemplos/revision/solicitud.json").read_bytes())
    js=cli.generar(const)
    r=js["recibo"]
    assert r["model_result"]=="supported" and r["decision"]=="abstain"
    assert r["request"]==const
    assert len(r["goals"].split("example : "))==4
    assert r["goals_sha256"]==hashlib.sha256(r["goals"].encode()).hexdigest()
    assert r["origin_id"]==hashlib.sha256(wire({k:v for k,v in r.items() if k!="origin_id"})).hexdigest()
    assert r["review_id"]==hashlib.sha256(wire([r["compile_run_id"],r["trace"]])).hexdigest()
    for alteracion in (b'{"a":1,"a":2}',b"NaN",b'{"x":1.0}',b'{"facts":{"k":1,"k":0}}',
                      b'{"x":9007199254740992}',b'[]',b'\xff',b" "*200001):
        invalido(lambda:cli.datos(alteracion))
    with tempfile.TemporaryDirectory() as d:
        carpeta=Path(d)
        recibo=carpeta/"recepcion.json"
        instancia=carpeta/"instancia.lean"
        original=carpeta/"conservada.json"
        recibo.write_bytes(wire(r))
        original.write_bytes(wire(const))
        instancia.write_bytes(js["lean"].encode())
        def comprobar():
            return cli.comprobar(recibo,lean,instancia,original,RAIZ/"docs/ejemplo.pdf")
        ok=comprobar()
        assert ok["comprobadas"]==5 and ok["decision"]=="abstain" and ok["admitted"] is False
        assert ok["origin_id"]==r["origin_id"] and ok["pdf_cotejado"] and ok["solicitud_cotejada"]
        assert not ok["binding"] and ok["proof_ref"] is None and ok["version_lean"] in {"4.24.0","4.37.1"}
        assert len(ok["axiomas"])==5
        assert r["resguardo_sha256"]==hashlib.sha256(r["resguardo"].encode()).hexdigest()
        assert r["request"]["documento"]["sha256"] in r["resguardo"]
        assert r["resguardo"] in js["lean"]
        carencia=js["lean"].replace('("actuacion_judicial_o_administrativa", .si)',
                                   '("actuacion_judicial_o_administrativa", .omitido)')
        assert carencia!=js["lean"]
        # Este mutante se deriva de una plantilla interna. Jamás se ejecuta una descarga.
        fallo=cli._lean(lean,carencia)
        assert fallo.returncode and "rfl" in fallo.stdout+fallo.stderr,(fallo.stdout+fallo.stderr)[:240]
        for doc in [wire(dict(r,resguardo="sustituido")),wire(dict(r,decision="apply")),wire(dict(r,admitted=0)),
                    wire(dict(r,goals=r["goals"]+"\n#eval 1")),wire(dict(r,trace=[])),
                    wire(dict(r,revision_id="0"*64)),wire(dict(r,extra="yes")),
                    wire(dict(r,origin_id="0"*64)),b'{"decision":"abstain",'+wire(r)[1:]]:
            recibo.write_bytes(doc)
            invalido(comprobar)
        recibo.write_bytes(wire(r))
        otro=copy.deepcopy(const)
        otro["facts"]={}
        otro_recibo=cli.generar(otro)["recibo"]
        otro["facts"]={next(iter(const["facts"])):None}
        nulo=cli.generar(otro)["recibo"]
        assert otro_recibo["goals"]==nulo["goals"] and otro_recibo["review_id"]!=nulo["review_id"]
        original.write_bytes(wire(otro))
        recibo.write_bytes(wire(otro_recibo))
        invalido(lambda: cli.comprobar(recibo,lean,None,original))
        original.write_bytes(wire(const))
        recibo.write_bytes(wire(r))
        invalido(lambda: cli.comprobar(recibo,lean,None,None,original))
        instancia.write_bytes(js["lean"].encode()+b"\n#eval 0")
        invalido(comprobar)
        # Incluso una diferencia benigna se rechaza antes de lanzar el ejecutable Lean.
        instancia.write_bytes(js["lean"].replace("\n","\r\n").encode())
        invalido(lambda: cli.comprobar(recibo,"inexistente",instancia))
        otro["facts"]={next(iter(const["facts"])):0}
        invalido(lambda:cli.generar(otro))
        print("Cinco objetivos verificados y sustituciones rechazadas. Decisión",ok["decision"],"Lean",ok["version_lean"])

if __name__=="__main__":
    main()
