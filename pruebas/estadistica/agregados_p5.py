"""Coteja agregados sintéticos existentes sin ejecutar ni importar el simulador."""
import argparse
import hashlib
import json
import math
from pathlib import Path
from control_p5 import analizar, clopper_superior, wilson


def comprobar_metrica(m):
    try:
        k,n=m['count'],m['denominator_valid']
        if type(k) is not int or type(n) is not int or n<1 or not 0<=k<=n:raise ValueError
        valores=[m['rate'],m['mcse'],*m['wilson95_mc_interval']]
        if not all(type(x) in (int,float) and math.isfinite(x) for x in valores):raise ValueError
        tasa=k/n; mcse=math.sqrt(tasa*(1-tasa)/n); intervalo=wilson(k,n)
        if abs(m['rate']-tasa)>1e-12 or abs(m['mcse']-mcse)>1e-12:raise ValueError
        if len(m['wilson95_mc_interval'])!=2 or any(abs(a-b)>1e-12 for a,b in zip(intervalo,m['wilson95_mc_interval'])):raise ValueError
        return []
    except (KeyError,TypeError,ValueError,OverflowError):return ['Métrica inconsistente']


def comprobar_semillas(training,validation,pilot):
    todas=[*training,*validation]
    return [] if all(type(s) is int and s>=0 for s in [*todas,pilot]) and len(set(todas))==len(todas) and pilot not in todas else ['Semillas inválidas o solapadas']


def validar_archivos(carpeta,paper,tabla):
    def invalido(_):raise ValueError('JSON con valor no finito')
    def cargar(name):return json.loads((carpeta/name).read_text(encoding='utf8'),parse_constant=invalido)
    def digest(name):return hashlib.sha256((carpeta/name).read_bytes()).hexdigest()
    plan=cargar('plan_calibracion_p5_v1.json');training=cargar('training_p5.json')
    validation=cargar('validation_p5.json');pilot=cargar('curva.json')
    referencia=analizar(paper,tabla); errores=[]
    def check(ok,msg):
        if not ok:errores.append(msg)
    check(referencia['estado']=='coincide_en_controles','El manuscrito o la tabla tienen discrepancias')
    plan_sha=digest('plan_calibracion_p5_v1.json');training_sha=digest('training_p5.json')
    sim_sha=digest('simulador.py');cal_sha=digest('calibrar.py')
    check(training['plan_sha256']==validation['plan_sha256']==plan_sha,'Huella del plan')
    check(validation['training_sha256']==training_sha,'Huella del ajuste')
    check(plan['simulator_sha256']==training['simulator_sha256']==validation['simulator_sha256']==sim_sha,'Huella del simulador')
    check(plan['calibrator_sha256']==training['code_sha256']==validation['code_sha256']==cal_sha,'Huella del calibrador')
    check(training['phase']=='training' and validation['phase']=='validation','Fases incorrectas')
    check(training['protocol_id']==validation['protocol_id']==plan['protocol_id'],'Protocolo inconsistente')
    config=plan['config'];seeds=plan['seeds'];escenarios=plan['scenarios']
    runtime=plan['runtime']
    check(training['python_version']==validation['python_version']==runtime['python_version_required'] and
          training['numpy_version']==validation['numpy_version']==runtime['numpy_version_required'],'Versiones registradas inconsistentes')
    check((config['familias'],config['cuestiones'],config['lectores'])==(40,2,12),'Dimensiones incompatibles con el manuscrito')
    check(config['margen_inferior']==.4 and config['margen_superior']==.6,'Márgenes distintos del manuscrito')
    check(config['alpha_familiar']==.05 and config['celdas_limite_familiar']==6,'Nivel familiar distinto del manuscrito')
    check(config['entrenamiento_por_celda']==10000 and config['validacion_por_celda']==20000 and config['tasa_objetivo_entrenamiento']==.035,'Tamaño o cola de entrenamiento')
    declarados=[(x['name'],x['rho_family'],x['rho_reader'],x['loss_mcar']) for x in escenarios]
    check(declarados==[('base',.1,.1,.05),('reader_rho_020',.1,.2,.05),('loss_010',.1,.1,.1)],'Escenarios distintos del manuscrito')
    check([tuple(x) for x in config['escenarios']]==declarados,'Escenarios duplicados difieren')
    check(config['semilla_entrenamiento_base']==seeds['training_base'] and config['semilla_validacion_base']==seeds['validation_base'],'Bases de semillas inconsistentes')
    t=training['result']['training_cells'];v=validation['validation_cells']
    check(len(t)==6 and len(v)==9,'Número de celdas incorrecto')
    critic=training['result']['critical']; candidatos=[];seed_t=[];seed_v=[];observados=set()
    for cell in t:
        nombre=cell['scenario'];s=[i for i,x in enumerate(escenarios) if x['name']==nombre]
        pi={.4:0,.6:1}.get(cell['p']);key=(nombre,cell['p'])
        if len(s)!=1 or pi is None or key in observados:
            errores.append('Celda de ajuste desconocida o duplicada');continue
        observados.add(key);seed_t.append(cell['seed']);n=cell['valid'];candidatos.append(cell['tail_critical_candidate'])
        check(cell['seed']==seeds['training_base']+1000*s[0]+10*pi,'Semilla de ajuste')
        check(n==config['entrenamiento_por_celda'] and cell['inconclusive']==0,'Tamaño de ajuste')
        rango=min(n,math.ceil((1-config['tasa_objetivo_entrenamiento'])*(n+1)))
        check(cell['selected_rank_1_based']==rango,'Rango de ajuste')
    check(len(observados)==6 and candidatos and all(math.isfinite(x) for x in candidatos) and math.isfinite(critic) and critic==max(candidatos),'Máximo de los seis críticos')
    check(abs(critic-referencia['analitica']['critico'])<1e-14 and validation['critical']==critic,'Crítico de validación')
    fronteras={x['escenario']:x for x in referencia['validacion']['fronteras']}
    etiquetas={'base':'Base','reader_rho_020':'Mayor variación entre lectores','loss_010':'Pérdida del 10 %'}
    potencias={x[0]:(float(x[1].replace(',','.'))/100,float(x[2].replace(',','.'))/100)
               for x in referencia['potencia_central_declarada_no_recalculada']}
    observados=set();comparadas=0;gate_calculados=[]
    for cell in v:
        nombre=cell['scenario'];s=[i for i,x in enumerate(escenarios) if x['name']==nombre]
        pi={.4:0,.6:1,.5:2}.get(cell['p']);key=(nombre,cell['p'])
        if len(s)!=1 or pi is None or key in observados or nombre not in etiquetas:
            errores.append('Celda de validación desconocida o duplicada');continue
        observados.add(key);seed_v.append(cell['seed'])
        check(cell['seed']==seeds['validation_base']+1000*s[0]+10*pi,'Semilla de validación')
        n=cell['n_validation'];valid=cell['valid'];incon=cell['inconclusive']
        check(n==config['validacion_por_celda'] and valid+incon==n and incon==0,'Tamaño o inconclusas de validación')
        for val in cell.values():
            if isinstance(val,dict) and {'count','denominator_valid','rate','mcse','wilson95_mc_interval'}<=set(val):
                comparadas+=1;check(not comprobar_metrica(val),'Métrica, error Monte Carlo o Wilson inconsistente')
                check(val['denominator_valid']==valid,'Denominador de métrica')
        if pi<2:
            k=cell['false_equivalence_acceptances'];limite=clopper_superior(k+incon,n,.05/6)
            check(k==fronteras[etiquetas[nombre]]['conteos'][pi],'Conteo de frontera frente a manuscrito')
            check(cell['size_gate_failure_count']==k+incon,'Conteo de fallo incluyendo inconclusas')
            check(abs(cell['cp_upper_one_sided_bonferroni']-limite)<1e-10,'Límite binomial exacto')
            check(cell['pass_cell']==(limite<=.05),'Regla de aceptación por celda')
            gate_calculados.append(limite<=.05)
            check(cell['calibrated_equivalence']['count']==k,'Conteo calibrado de frontera')
        else:
            normal,ajustado=potencias[etiquetas[nombre]]
            ma=cell['calibrated_equivalence_pilot_power_reference'];mn=cell['original_z90_equivalence_power_reference']
            check(abs(ma['rate']-ajustado)<0.0000051 and abs(mn['rate']-normal)<0.0000051,'Potencia central frente a manuscrito')
    check(len(observados)==9,'Faltan celdas de validación')
    gate=validation['simultaneous_size_gate']
    check(gate['checks']==6 and len(gate_calculados)==6 and gate['passed']==all(gate_calculados),'Resultado del control simultáneo')
    check(not comprobar_semillas(seed_t,seed_v,2026),'Semillas de fases solapadas')
    curva=pilot['curva'];pc={x['supuestos']['probabilidad']:x for x in curva}
    check(len(curva)==3 and len(pc)==3,'Puntos iniciales incompletos o duplicados')
    for prob,cuenta in zip((.4,.5,.6),referencia['primer_ensayo']['conteos']):
        x=pc.get(prob)
        check(bool(x) and x['aceptaciones']==cuenta and x['supuestos']['repeticiones']==3000 and x['supuestos']['semilla']==2026,'Conteo o semilla del piloto')
        if x:
            rate=cuenta/3000;mc=math.sqrt(rate*(1-rate)/3000);ci=wilson(cuenta,3000)
            check(abs(x['tasa_declaracion_equivalencia']-rate)<1e-12 and abs(x['error_monte_carlo']-mc)<1e-12 and
                  len(x['intervalo_mc_95_wilson'])==2 and all(abs(a-b)<1e-12 for a,b in zip(ci,x['intervalo_mc_95_wilson'])),'Métrica del piloto inconsistente')
    return {'estado':'discrepancia' if errores else 'coincide_en_controles','errores':errores,
            'celdas_entrenamiento':len(t),'celdas_validacion':len(v),'metricas_recalculadas':comparadas,
            'semillas_distintas_entre_fases':not comprobar_semillas(seed_t,seed_v,2026),
            'huellas_internas_coinciden':training['plan_sha256']==validation['plan_sha256']==plan_sha and
                validation['training_sha256']==training_sha and plan['simulator_sha256']==sim_sha and plan['calibrator_sha256']==cal_sha,
            'critico':critic,
            'alcance':'Comprueba coherencia de agregados registrados, no reproduce los sorteos ni prueba independencia estadística o eficacia judicial.'}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--historico',required=True,type=Path)
    parser.add_argument('--paper',required=True,type=Path)
    parser.add_argument('--tabla',required=True,type=Path)
    args=parser.parse_args()
    try:r=validar_archivos(args.historico,args.paper,args.tabla)
    except (OSError,ValueError,KeyError,TypeError) as exc:
        print(json.dumps({'estado':'no_evaluable','motivo':str(exc)},ensure_ascii=True));return 2
    print(json.dumps(r,ensure_ascii=True,indent=2));return 1 if r['errores'] else 0


if __name__=='__main__':
    raise SystemExit(main())
