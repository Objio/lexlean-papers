"""Contraste independiente de una transcripción sintética del ensayo de P5."""
import argparse
import hashlib
import json
from pathlib import Path
import re

ETAPAS=('PRIMERA','APELACION','CASACION')
VALORES={'SI','NO','DESCONOCIDO'}


def evaluar_regla(regla,hechos):
    if not isinstance(regla,dict) or not regla or not isinstance(hechos,dict):
        raise ValueError('Se requieren regla y hechos explícitos')
    if any(not isinstance(k,str) or not k or v not in ('SI','NO') for k,v in regla.items()):
        raise ValueError('Regla inválida')
    if any(k not in hechos or hechos[k] not in VALORES for k in regla):
        raise ValueError('Falta un hecho o tiene valor inválido')
    # En la demostración, cualquier incógnita exige abstención incluso si otra condición falla.
    if any(hechos[k]=='DESCONOCIDO' for k in regla):return 'ABSTENER'
    return 'SI' if all(hechos[k]==v for k,v in regla.items()) else 'NO'


def resumir(filas):
    claves=set();respondidas=0;coincidencias=0;abstenciones=0
    for fila in filas:
        if set(fila)!={'cadena','etapa','cuestion','respuesta','referencia'}:
            raise ValueError('Comparación mal formada')
        key=(fila['cadena'],fila['etapa'],fila['cuestion'])
        if key in claves:raise ValueError('Comparación repetida')
        claves.add(key)
        if fila['respuesta'] not in ('SI','NO','ABSTENER') or fila['referencia'] not in ('SI','NO'):
            raise ValueError('Valor no reconocido')
        if fila['respuesta']=='ABSTENER':abstenciones+=1
        else:
            respondidas+=1
            coincidencias+=fila['respuesta']==fila['referencia']
    n=len(filas)
    return {'n_objetivos':n,'n_respondidas':respondidas,'n_coincidencias':coincidencias,
            'n_abstenciones':abstenciones,'n_discrepancias':respondidas-coincidencias,
            'cobertura':respondidas/n if n else None,
            'coincidencia_condicional':coincidencias/respondidas if respondidas else None,
            'coincidencia_total':coincidencias/n if n else None}


def reconstruir(datos):
    if not isinstance(datos,dict) or set(datos)!={'naturaleza','descripcion','reglas','cadenas'} or datos['naturaleza']!='sintetica':
        raise ValueError('Se admite exclusivamente el contrato sintético')
    reglas=datos['reglas'];cadenas=datos['cadenas']
    if not isinstance(reglas,dict) or set(reglas)!=set(ETAPAS) or not isinstance(cadenas,list) or len(cadenas)!=2:
        raise ValueError('Se requieren dos cadenas y tres etapas')
    if any(not isinstance(reglas[e],dict) or len(reglas[e])!=2 for e in ETAPAS):
        raise ValueError('Se requieren dos cuestiones por etapa')
    ids=[c.get('id') for c in cadenas if isinstance(c,dict)]
    if len(ids)!=2 or len(set(ids))!=2 or any(not isinstance(i,str) or not i for i in ids):
        raise ValueError('Cadenas sin identidad única')
    predicciones=[]
    for cadena in cadenas:
        if set(cadena)!={'id','hechos','referencias'} or set(cadena['hechos'])!=set(ETAPAS) or set(cadena['referencias'])!=set(ETAPAS):
            raise ValueError('Etapas incompletas')
        for etapa in ETAPAS:
            hechos=cadena['hechos'][etapa];preguntas=reglas[etapa]
            requeridos=set().union(*(set(r) for r in preguntas.values()))
            if not isinstance(hechos,dict) or set(hechos)!=requeridos:
                raise ValueError('El sobre no coincide con los hechos de esta etapa')
            for cuestion,regla in preguntas.items():
                predicciones.append({'cadena':cadena['id'],'etapa':etapa,'cuestion':cuestion,
                                     'respuesta':evaluar_regla(regla,hechos)})
    # Referencias y puntuación se consideran después de formar todas las predicciones.
    index={c['id']:c for c in cadenas};filas=[]
    for p in predicciones:
        ref=index[p['cadena']]['referencias'][p['etapa']]
        if not isinstance(ref,dict) or set(ref)!=set(reglas[p['etapa']]):
            raise ValueError('Referencias incompletas')
        filas.append({**p,'referencia':ref[p['cuestion']]})
    out=resumir(filas)
    caso_a=next((c for c in cadenas if c['id']=='A'),None)
    if caso_a is None:raise ValueError('Falta el control contrafactual A')
    hechos=caso_a['hechos']['PRIMERA'];regla=reglas['PRIMERA']['FONDO']
    if hechos.get('PAGO_PROBADO')!='NO':raise ValueError('Falta el control de pago')
    antes=evaluar_regla(regla,hechos);despues=evaluar_regla(regla,{**hechos,'PAGO_PROBADO':'SI'})
    return {**out,'predicciones':predicciones,
            'contrafactual':{'antes':antes,'despues':despues,'puntuado':False}}


def comprobar_articulo(texto,r):
    errores=[]
    esperadas={'Cobertura':(r['n_respondidas'],r['n_objetivos']),
               'Coincidencia entre respuestas':(r['n_coincidencias'],r['n_respondidas']),
               'Coincidencia sobre el programa completo':(r['n_coincidencias'],r['n_objetivos'])}
    for titulo,(num,den) in esperadas.items():
        pattern=r'^\|\s*'+re.escape(titulo)+r'\s*\|\s*(\d+)\s+[^|]+\|\s*(\d+)\s+[^|]+\|\s*(\d+)\s*/\s*(\d+)\s*\|'
        matches=re.findall(pattern,texto,re.MULTILINE)
        if len(matches)!=1 or tuple(map(int,matches[0]))!=(num,den,num,den):errores.append(titulo)
    return errores


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--paper',required=True,type=Path)
    parser.add_argument('--datos',type=Path,default=Path(__file__).resolve().with_name('datos_sinteticos.json'))
    args=parser.parse_args()
    try:
        data=json.loads(args.datos.read_text(encoding='utf8'))
        paper=args.paper.read_text(encoding='utf8');resultado=reconstruir(data)
        fallos=comprobar_articulo(paper,resultado)
        salida={'estado':'discrepancia' if fallos else 'coincide_en_controles',
                'alcance':'Transcripción sintética y recálculo independiente, sin ejecución del software histórico ni custodia independiente.',
                'paper_sha256':hashlib.sha256(args.paper.read_bytes()).hexdigest(),
                'datos_sha256':hashlib.sha256(args.datos.read_bytes()).hexdigest(),
                'agregados':{k:v for k,v in resultado.items() if k!='predicciones'},'fallos_tabla':fallos}
        print(json.dumps(salida,ensure_ascii=True,indent=2));return 1 if fallos else 0
    except (OSError,ValueError,KeyError,TypeError) as exc:
        print(json.dumps({'estado':'no_evaluable','motivo':str(exc)},ensure_ascii=True));return 2


if __name__=='__main__':raise SystemExit(main())
