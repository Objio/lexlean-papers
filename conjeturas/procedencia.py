"""Censo finito de procedencia. El segundo recorrido no evalúa ni traduce Lean."""
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import product
import json
import os
from pathlib import Path
import shutil
import subprocess

RAIZ = Path(__file__).resolve().parents[1]
PLAN = RAIZ/"plan/procedencia-v1.json"
SELLO = "70c2406c819ec6c403b094769e8013bd94cd78a0ceefe48653a41d9f228df52b"


def exigir(b):
    if not b:
        raise ValueError("No se reproduce el contraste de procedencia.")


def canon(x):
    return json.dumps(x,ensure_ascii=False,separators=(",",":"),sort_keys=True,allow_nan=False).encode("utf8")


def huella(x):
    return sha256(x).hexdigest()


def plan():
    texto=PLAN.read_bytes()
    exigir(huella(texto)==SELLO)
    p=json.loads(texto)
    for nombre,h in p["insumos"].items():
        exigir(huella((RAIZ/nombre).read_bytes())==h)
    return p


def navegador():
    # El censo usa el mismo módulo público que el cuadro de revisión.
    env={k:v for k,v in os.environ.items() if k not in ("NODE_OPTIONS","NODE_PATH")}
    proc=subprocess.run([shutil.which("node") or "node",str(RAIZ/"pruebas/censo.mjs")],
        capture_output=True,env=env,cwd=RAIZ,timeout=40)
    exigir(proc.returncode==0 and not proc.stderr)
    return json.loads(proc.stdout)


def enumerar():
    """Segunda implementación basada en posiciones, signos y tabla de verdad.

    Solo comparte el diccionario impreso de perfiles. No lee los objetivos
    de referencia ni ejecuta el código del catálogo JavaScript.
    """
    p=plan()
    s=(RAIZ/"docs/anclas.mjs").read_text(encoding="utf8").split("export const PERFILES = ")
    exigir(len(s)==2)
    perfiles=json.loads(s[1].strip().removesuffix(";"))
    exigir(sorted(perfiles)==p["poblacion"]["perfil"])
    filas=[]
    for art in sorted(perfiles):
        ficha=perfiles[art]
        regla=ficha["rule"]
        signos={k:True for k in sorted(regla["requires"])}
        signos.update({k:False for k in sorted(regla["exceptions"])})
        nombres=sorted(signos)
        exigir(len(signos)==len(regla["requires"])+len(regla["exceptions"]) and 1<=len(nombres)<=3)
        op=tuple((nombres.index(k),b) for k,b in signos.items())
        for estados in product((True,False,None,"absent"),repeat=len(nombres)):
            mask=tuple(x!="absent" for x in estados)
            normal=tuple(x if type(x) is bool else None for x in estados)
            traza=[]
            for k,b in signos.items():
                i=nombres.index(k)
                v=normal[i]
                t="absent" if not mask[i] else "unknown" if v is None else "satisfied" if v is b else "blocks"
                traza.append(dict(premise_id=k,expected=b,assumed=v,state=t,revision_id=ficha["revision_id"]))
            bloquean=sum(normal[i] is not None and normal[i] is not b for i,b in op)
            ausentes=normal.count(None)
            resultado="blocked" if bloquean else "open" if ausentes else "supported"
            fila=dict(perfil=art,estados=estados,positions=nombres,trace=traza,model_result=resultado)
            filas.append((fila,op,normal,mask,bloquean,ausentes))
    return filas


def particion(claves):
    """Compara membresía por índice, no solo la forma del histograma."""
    grupos=defaultdict(list)
    for i,k in enumerate(claves):
        grupos[k].append(i)
    return sorted(grupos.values())


def medir(claves):
    clases=particion(claves)
    exigir(bool(clases))
    n=len(claves)
    hist=Counter(map(len,clases))
    mas=max(hist)
    # Etiqueta local y tabla de recuperación. La cifra se calcula después del censo.
    pares=[(claves[i],rango,i) for grupo in clases for rango,i in enumerate(grupo)]
    tabla={(k,extra):i for k,extra,i in pares}
    exigir(len(tabla)==n and sorted(tabla.values())==list(range(n)))
    exigir(all(tabla[k,rango]==i for k,rango,i in pares))
    forzados=sum(len(g)-1 for g in clases)
    abstener=sum(len(g) for g in clases if len(g)>1)
    exigir(forzados==n-len(clases) and abstener==n-hist[1])
    return dict(clases=len(clases),histograma={str(k):hist[k] for k in sorted(hist)},
        errores_minimos=forzados,abstenciones_minimas=abstener,
        peor_ambiguedad=mas,bits=(mas-1).bit_length(),
        particion_sha256=huella(canon(clases)))


def contrastar(web,python):
    p=plan()
    exigir(len(web)==len(python)==240)
    dos,tres,firmas,ref,presencia=[],[],[],[],[]
    ajustes=Counter()
    for dato,(esperado,ops,values,mask,opuestos,faltan) in zip(web,python):
        exigir(type(dato) is dict and set(dato)==set(esperado)|{"goals"})
        exigir(canon({k:dato[k] for k in esperado})==canon(esperado))
        g=dato["goals"]
        exigir(type(g) is str and g.count("example : ")==3)
        dos.append("\n".join(g.split("\n")[:2]))
        tres.append(g)
        firmas.append((ops,values))
        ref.append(esperado["perfil"])
        presencia.append(mask)
        ajustes[opuestos,faltan]+=1
    hashes=[huella(canon([[f["perfil"],f["estados"],huella(g.encode("utf8"))]
                  for f,g in zip(web,ff)])) for ff in (dos,tres)]
    exigir(hashes==p["contraste"]["objetivos"])
    exigir(particion(dos)==particion(tres)==particion(firmas))

    def observar(base):
        return dict(G=base,GP=list(zip(base,ref)),GM=list(zip(base,presencia)),GPM=list(zip(base,ref,presencia)))

    m=observar(tres)
    externo=observar(firmas)
    resultados={}
    for nombre,c in m.items():
        exigir(particion(c)==particion(externo[nombre]))
        r=medir(c)
        exigir([r["clases"],r["errores_minimos"],r["abstenciones_minimas"]]==p["contraste"][nombre])
        resultados[nombre]=r
    grande=max(particion(tres),key=len)
    exigir(all(all(v is None or v=="absent" for v in web[i]["estados"]) for i in grande))
    testigo={"perfiles":sorted({ref[i] for i in grande}),"filas":len(grande),
        "objetivos_sha256":huella(tres[grande[0]].encode("utf8")),
        "indices_desde_cero":grande}
    return dict(protocolo=p["protocolo"],plan_sha256=SELLO,perfiles=len(set(ref)),entradas=len(web),
        resultados=dict(Counter(t["model_result"] for t in web)),
        objetivos=hashes,proyecciones=resultados,testigo_mayor=testigo,
        para_activar=[{"rectificaciones":a,"datos_nuevos":b,"entradas":n}
                      for (a,b),n in sorted(ajustes.items())],
        alcance=p["limites"])


def reproducir():
    return contrastar(navegador(),enumerar())


if __name__=="__main__":
    print(json.dumps(reproducir(),indent=2,ensure_ascii=False))
