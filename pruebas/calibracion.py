"""Calibración de P5. El modo completo exige el entorno exacto del plan."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import platform
import subprocess
import sys
import tempfile

if not __debug__:
    raise SystemExit("Ejecutar sin optimización")
RAIZ=Path(__file__).resolve().parents[1]
PREFIJO="papers/serie/potencia/"
SELLOS={
    "papers/serie/potencia/simulador.py": "7dfec5f7ebb7004252a5fa8f9d81cd9c28f330bf35826a945ddeb0d4ec69ea62",
    "papers/serie/potencia/plan_calibracion_p5_v1.json": "cd0c1c6484e1ed9fb76eb3a0485cd75fb9910c02033e8abf7b5e882378314a90",
    "papers/serie/potencia/calibrar.py": "b85ec8d70c35ec13b9aacc9dd17c057c3408b5bec907b93606a7f1f89b096dd7",
    "papers/serie/potencia/training_p5.json": "f353c08b48ed42709c5f97db173bff43ab4ed81dbb94984e274cc97e8f10412d",
    "papers/serie/potencia/validation_p5.json": "b2c8f88d641cdfe7c9c070f5d63be0fe085c3f408e8acd2e780d8b0cfe2c340e",
    "test_serie_calibracion.py": "799537d8d57c4e152be6c362c830bfe2aaace295a80692b7b59967fce75a67e9",
    "test_serie_potencia.py": "aefc937d37a81ff6026935531a95fc8824fda64f0319879538bd39310fa87ad3"
}


def comprobar_bytes(datos):
    if set(datos)!=set(SELLOS):
        raise ValueError("Inventario incompleto o ajeno al estudio")
    for nombre,digest in SELLOS.items():
        if sha256(datos[nombre]).hexdigest()!=digest:
            raise ValueError("Cambió la revisión de "+nombre)


def verificar():
    datos={nombre:(RAIZ/nombre).read_bytes() for nombre in SELLOS}
    comprobar_bytes(datos)
    for caso in SELLOS:
        try:
            comprobar_bytes({**datos,caso:datos[caso]+b" "})
        except ValueError:
            continue
        raise AssertionError("Control de alteración aceptado")
    plan=json.loads(datos[PREFIJO+"plan_calibracion_p5_v1.json"])
    t=json.loads(datos[PREFIJO+"training_p5.json"])
    v=json.loads(datos[PREFIJO+"validation_p5.json"])
    assert t["phase"]=="training" and v["phase"]=="validation"
    assert plan["test_sha256"]==SELLOS["test_serie_calibracion.py"]
    for fase in [t,v]:
        assert fase["plan_sha256"]==SELLOS[PREFIJO+"plan_calibracion_p5_v1.json"]
        assert fase["simulator_sha256"]==plan["simulator_sha256"]==SELLOS[PREFIJO+"simulador.py"]
        assert fase["code_sha256"]==plan["calibrator_sha256"]==SELLOS[PREFIJO+"calibrar.py"]
        for k in ("python","numpy"):
            assert fase[k+"_version"]==plan["runtime"][k+"_version_required"]
    assert v["training_sha256"]==SELLOS[PREFIJO+"training_p5.json"]
    train=t["result"]["training_cells"]
    val=v["validation_cells"]
    assert len(train)==6 and len(val)==9
    assert t["result"]["critical"]==v["critical"]==max(f["tail_critical_candidate"] for f in train)
    assert len({f["seed"] for f in train+val})==15
    for celdas,fase,probabilidades,n in ((train,"training",[.4,.6],10000),(val,"validation",[.4,.6,.5],20000)):
        for i,(nombre,*_) in enumerate(plan["config"]["escenarios"]):
            for j,p in enumerate(probabilidades):
                celda,=[f for f in celdas if (f["p"],f["scenario"])==(p,nombre)]
                assert celda["seed"]==plan["seeds"][fase+"_base"]+i*1000+j*10
                assert celda["valid"]+celda["inconclusive"]==n
    assert [f["calibrated_equivalence_pilot_power_reference"]["count"] for f in val if f["p"]==.5]==[5430,730,5450]
    assert [f["size_gate_failure_count"] for f in val if f["p"]!=.5]==[529,507,168,156,554,512]
    assert v["simultaneous_size_gate"]["passed"] is True
    print("Plan, fuentes, 15 semillas, agregados y siete mutaciones comprobados.",flush=True)
    return plan


def repetir(plan):
    import numpy
    if (platform.python_version(),numpy.__version__)!=(
            plan["runtime"]["python_version_required"],plan["runtime"]["numpy_version_required"]):
        raise SystemExit("Reproducción completa requiere Python 3.13.11 y NumPy 2.2.6")
    python=[sys.executable,"-B"]
    subprocess.run(python+["-m","unittest","test_serie_potencia","test_serie_calibracion"],
                   cwd=RAIZ,check=True,timeout=240)
    with tempfile.TemporaryDirectory() as tmp:
        for etapa in ("training","validation"):
            destino=Path(tmp)/(etapa+"_p5.json")
            orden=python+[PREFIJO+"calibrar.py",etapa,"--out",str(destino),
                          "--plan",PREFIJO+"plan_calibracion_p5_v1.json",
                          "--plan-sha256",SELLOS[PREFIJO+"plan_calibracion_p5_v1.json"]]
            if etapa=="validation":
                orden+=["--training",str(Path(tmp)/"training_p5.json"),
                        "--training-sha256",SELLOS[PREFIJO+"training_p5.json"]]
            subprocess.run(orden,cwd=RAIZ,check=True,timeout=1800)
            if destino.read_bytes()!=(RAIZ/PREFIJO/destino.name).read_bytes():
                raise SystemExit("No se reprodujo el archivo completo de "+etapa)
            print(etapa,"idéntico byte por byte",sha256(destino.read_bytes()).hexdigest(),flush=True)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--completo",action="store_true",help="Rehacer los dos lotes en un directorio temporal")
    args=cli.parse_args()
    plan=verificar()
    if args.completo:
        repetir(plan)
