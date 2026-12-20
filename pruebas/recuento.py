"""Repetir el ensayo de búsqueda y contrastar todos los campos del informe."""
import json
import sys
import subprocess
from pathlib import Path
if not __debug__:
    raise SystemExit("Ejecutar sin optimización")
raiz = Path(__file__).resolve().parents[1]
programa = raiz/"conjeturas/conjeturas.py"
informe = raiz/"conjeturas/resultado.json"
r = subprocess.run([sys.executable, "-B", programa], cwd=raiz, encoding="utf8",
                   capture_output=True,timeout=180,check=True)
generado = json.loads(r.stdout)
assert generado.get("validado_finito") is True
assert len(generado["controles_negativos"]) == 6
assert r.stdout.encode("utf8") == informe.read_bytes(), "El informe cambió. Investigue antes de actualizarlo"
for nombre in generado["formal"]["teoremas"]:
    assert "theorem "+nombre+" " in (raiz/"formal/Quorum.lean").read_text(encoding="utf8")
print("Informe finito reproducido. Seis controles y referencias comprobados.")
