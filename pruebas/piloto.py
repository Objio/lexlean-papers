"""Repite el ensayo exploratorio conservando el defecto de diseño documentado en P5."""
from pathlib import Path
import json
import platform
import sys

base=Path(__file__).resolve().parents[1]/"papers/serie/potencia"
sys.path.insert(0,str(base))
from simulador import Config, simular

if platform.python_version()!="3.13.11":
    raise SystemExit("La comparación exacta del piloto usa Python 3.13.11")
original=json.loads((base/"curva.json").read_bytes())
actual={"curva":[simular(Config(familias=40,probabilidad=p,repeticiones=3000,semilla=2026))
                 for p in (0.4,0.5,0.6)]}
if actual!=original or [v["aceptaciones"] for v in actual["curva"]]!=[160,1393,188]:
    raise SystemExit("Diferencia respecto del piloto original")
print("Los tres objetos del piloto coinciden en todos los campos. 9.000 réplicas con una semilla reutilizada.")
