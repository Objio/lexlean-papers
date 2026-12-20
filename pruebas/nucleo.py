"""Comprueba el núcleo y exige que Lean rechace enunciados deliberadamente falsos."""
import itertools
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]

def ejecutar(lean, ruta):
    return subprocess.run([str(lean), "-j1", str(ruta)], capture_output=True, text=True, encoding="utf8",
                          errors="replace", timeout=240)

def comprobar(lean):
    entrada = RAIZ / "formal/Nucleo.lean"
    assert entrada.is_file(), "Falta la implementación del núcleo"
    base=entrada.read_text(encoding="utf-8")
    assert not re.search(r"\b(sorry|admit|axiom|unsafe|partial|extern|native_decide|run_cmd)\b", base), "Dependencia no admitida"
    version=subprocess.check_output([lean, "--version"],text=True).strip()
    assert re.search(r"version 4\.(24\.0|37\.1)\b",version), version
    controles = [
        "open LexLean.Nucleo",
        'def clave : Clave := ⟨"ejemplo", "versión-a", "acto", "persona", "t1", "conclusión"⟩',
        'def otra : Clave := {clave with momento := "t2"}',
        'example : decidir clave [{clave := otra, aFavor := true}] = .sinDato := by decide',
        'example : decidir clave [⟨clave,true⟩,⟨otra,false⟩] = .afirmada := by decide',
        'example (k : Clave) (xs : List Soporte) : ¬ (certifica k xs true ∧ certifica k xs false) := noDoble k xs',
        'example (k : Clave) (xs : List Soporte) (h : decidir k xs = .conflicto) (b : Bool) : ¬ certifica k xs b := bloquearConflicto k xs h b',
        'example (k : Clave) (xs : List Soporte) (h : decidir k xs = .sinDato) (b : Bool) : ¬ certifica k xs b := bloquearAusencia k xs h b',
        'example (k : Clave) (xs : List Soporte) (s : Soporte) (h : s.clave ≠ k) : decidir k (s :: xs) = decidir k xs := ajeno k xs s h',
        'example (k : Clave) (xs : List Soporte) (s : Soporte) : decidir k (s :: s :: xs) = decidir k (s :: xs) := mismoSoporte k xs s',
        'example (k : Clave) (xs : List Soporte) (b : Bool) : certifica k xs b ↔ decidir k xs = (if b then .afirmada else .negada) := exactitud k xs b',
        'example (k : Clave) (xs : List Soporte) (s t : Soporte) : decidir k (s :: t :: xs) = decidir k (t :: s :: xs) := intercambio k xs s t',
        'def pA : Pieza := ⟨⟨clave,true⟩,⟨"A",3,"inciso"⟩⟩',
        'def pB : Pieza := ⟨⟨clave,false⟩,⟨"B",5,"numeral"⟩⟩',
        'def pC : Pieza := ⟨⟨otra,true⟩,⟨"C",5,"inciso"⟩⟩',
        'example : (rastrear clave [pA,pB,pC]).aFavor.map (·.origen.documento) = ["A"] := by decide',
        'example : (rastrear clave [pA,pB,pC]).enContra.map (·.origen.pagina) = [5] := by decide',
        'example : (rastrear clave [pA,pB,pC]).estado = .conflicto := by decide',
        'example (k : Clave) (xs : List Pieza) : (rastrear k xs).estado = .conflicto ↔ (∃ p, p ∈ (rastrear k xs).aFavor) ∧ (∃ p, p ∈ (rastrear k xs).enContra) := conflictoConRastros k xs',
        *["#print axioms "+n for n in ("noDoble", "bloquearConflicto", "bloquearAusencia", "ajeno", "mismoSoporte", "exactitud", "intercambio", "exactitudTraza", "trazaSoporte", "conflictoConRastros")]
    ]
    for pos,neg in itertools.product(range(4),repeat=2):
        xs=["⟨clave,true⟩"]*pos+["⟨clave,false⟩"]*neg
        estado = ("conflicto" if neg else "afirmada") if pos else ("negada" if neg else "sinDato")
        for orden in [xs,list(reversed(xs))]:
            controles.append(f"example : decidir clave [{','.join(orden)}] = .{estado} := by decide")
    with tempfile.TemporaryDirectory() as d:
        ruta=Path(d)/"Control.lean"
        fuente=base+"\n"+"\n".join(controles)+"\n"
        ruta.write_text(fuente,encoding="utf8")
        res=ejecutar(lean,ruta)
        assert not res.returncode, (res.stdout+res.stderr)[:1450]
        assert 'sorryAx' not in res.stdout and 'warning:' not in res.stdout
        assert res.stdout.count('depends on axioms:') + res.stdout.count('does not depend on any axioms') == 10, res.stdout[:900]
        for deps in re.findall(r"depends on axioms:\s*\[([^\]]*)\]",res.stdout):
            assert {x.strip() for x in deps.split(",")} <= {"propext","Quot.sound","Classical.choice"},deps
        for falso in [
            "decidir clave [⟨clave,true⟩,⟨clave,false⟩] = .afirmada",
            "decidir clave [] = .negada",
            "(rastrear clave [pA,pB,pC]).enContra.length = 0",
            "decidir clave [⟨otra,true⟩] = .afirmada",
        ]:
            ruta.write_text(fuente + "example : "+falso+" := by decide\n",encoding="utf8")
            error=ejecutar(lean,ruta)
            assert error.returncode!=0 and "decide" in error.stdout and ("false" in error.stdout or "decided" in error.stdout),error.stdout[:390]
        return {"version":version.split(",")[0]+")","estados":4,"casos_finitos":37,"enunciados_generales":10,
                "controles_rechazados":4}

if __name__=="__main__":
    if not __debug__: raise SystemExit("Ejecutar sin -O")
    print(comprobar(sys.argv[1] if len(sys.argv)>1 else (shutil.which("lean") or "lean")))
