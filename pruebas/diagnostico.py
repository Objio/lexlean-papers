"""Controles de aceptación de los ejemplos didácticos. Se ejecutan en un directorio temporal."""
import sys
import shutil
import re
if not __debug__: raise SystemExit('Ejecutar sin -O')
from pathlib import Path
from tempfile import TemporaryDirectory
from subprocess import run
base = Path(__file__).resolve().parents[1]
formal = base / "formal"
lean = Path(sys.argv[1] if len(sys.argv) > 1 else (shutil.which("lean") or "lean")).resolve(strict=True)
assert lean.name in {"lean","lean.exe"}
tests = '''
open LEXLEAN.Diagnostico
example : revisar (some 5) (some false) = .permite := by decide
example : revisar (some 4) none = .umbralIncumplido := by decide
example : revisar (some 5) (some true) = .conflicto := by decide
example : revisar (some 5) none = .indeterminado := by decide
example : revisar none (some false) = .indeterminado := by decide
example : revisar (some 4) (some true) = .prohibe := by decide
example (n : Nat) : revisar (some n) (some true) = .conflicto ↔ 5 ≤ n :=
  conflicto_iff n
example (n : Nat) (h : 5 ≤ n) : revisar (some n) (some false) = .permite :=
  autorizacion n h
'''
with TemporaryDirectory() as tmp:
    print(run([lean, '--version'], capture_output=True, encoding="utf8").stdout.strip())
    test_file = Path(tmp)/"Ejemplos.lean"
    src=formal / "Diagnostico.lean"
    test_file.write_text((src.read_text(encoding="utf8") if src.exists() else "")+"\n"+tests,encoding="utf8")
    r=run([lean, '-j1',test_file],capture_output=True, encoding="utf8", errors="replace",timeout=210)
    if r.returncode: print((r.stdout+r.stderr)[:430]);sys.exit(r.returncode)
    if 'sorryAx' in r.stdout: raise ValueError("Marcador de prueba incompleta")
    # Control negativo intencionado. En el borde el umbral estricto rechaza y el inclusivo admite.
    test_file.write_text(src.read_text(encoding="utf8") + "\nexample : 5 > (5:Nat) := by decide\n", encoding="utf8")
    r=run([lean, '-j1',test_file],capture_output=True, encoding="utf8",errors="replace",timeout=210)
    assert r.returncode and ('decide' in r.stdout or 'false' in r.stdout), r.stdout[-220:]
    print("Ocho objetivos y control negativo correctos")
    for name in ("Diagnostico", "ReviewIR", "Quorum"):
        p=formal/(name+".lean")
        assert not re.search(r"\b(sorry|admit|axiom|unsafe|partial|extern|native_decide|run_cmd)\b",p.read_text(encoding="utf8")),name
        r=run([lean, '-j1',p],capture_output=True, encoding="utf8", errors="replace",timeout=210)
        assert not r.returncode and "sorryAx" not in r.stdout and "declaration uses" not in r.stdout, (p.name,(r.stdout+r.stderr)[:740])
        print(p.name,"verificado")
