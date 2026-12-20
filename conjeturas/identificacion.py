"""Recuento finito de tablas de activación con y sin prioridad. No requiere red."""
from collections import Counter
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import comprobar_caso as cli


def huella_plan():
    return sha256((ROOT/"plan/identificacion-v1.json").read_bytes()).hexdigest()


def clasificar(a,b,*,prioridad):
    for tabla in (a,b):
        if (not isinstance(tabla,(tuple,list)) or len(tabla) not in (1,2,4,8) or
                not all(type(bit) is int and bit in (0,1) for bit in tabla)):
            raise ValueError("Se requieren tablas binarias completas de una, dos, cuatro u ocho filas")
    if len(a)!=len(b) or type(prioridad) is not bool:
        raise ValueError("Dimensiones distintas o prioridad inválida")
    return tuple("conflicto" if x and y and not prioridad else
                 "negada" if y else "afirmada" if x else "sinDato" for x,y in zip(a,b))


def medir(n):
    if type(n) is not int or not 0<=n<=3:
        raise ValueError("Dominio finito fuera de protocolo")
    m=2**n
    funciones=list(product((0,1),repeat=m))
    prioritarias=Counter()
    sin_preferencia=set()
    total=0
    for permiso in funciones:
        for prohibicion in funciones:
            prioritarias[clasificar(permiso,prohibicion,prioridad=True)]+=1
            sin_preferencia.add(clasificar(permiso,prohibicion,prioridad=False))
            total+=1
    # Cada clase contiene todas las parejas de funciones que dan la misma tabla observable.
    hist=Counter(prioritarias.values())
    if any(cantidad!=2**tabla.count("negada") for tabla,cantidad in prioritarias.items()):
        raise ValueError("Multiplicidad contraria a la predicción")
    return {"n":n,"filas":m,"pares":total,"tablas_con_prioridad":len(prioritarias),
            "tablas_sin_prioridad":len(sin_preferencia),
            "multiplicidades":{str(k):hist[k] for k in sorted(hist)},
            "pares_indistinguibles":sum(x*(x-1)//2 for x in prioritarias.values())}


def solicitudes(sin):
    s=cli.ejemplo()["entrada"]
    if sin:
        s["vinculo"]=None
        s["caso"]["reglas"][1]["superiores"]=[]
    primero=cli.generar(s)
    s["caso"]["reglas"][1]["requiere"].append("H_EXCEPCION")
    s["revisiones"]["N_INF"]["fundamento"]="Variante del ejercicio que exige la excepción para permitir."
    segundo=cli.generar(s)
    return [primero["huella"],segundo["huella"]]


def calcular():
    return {"protocolo":"lexleanrd.identificacion/1","plan_sha256":huella_plan(),
            "recuentos":[medir(n) for n in range(4)],
            "solicitudes":{"con_prioridad":solicitudes(False),"sin_prioridad":solicitudes(True)},
            "alcance":"Funciones de activación binarias sin restricción sintáctica. Ensayo sintético sin estimaciones poblacionales."}


if __name__=="__main__":
    print(json.dumps(calcular(),ensure_ascii=False,indent=2))
