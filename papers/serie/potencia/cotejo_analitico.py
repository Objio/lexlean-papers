"""Contraste numérico independiente de agregados sintéticos sin realizar sorteos."""
import argparse
import json
import math
from pathlib import Path

from scipy.integrate import quad
from scipy.special import ndtr, ndtri
from scipy.stats import beta

ALFA = .05 / 9


def proporcion_poblacional(p):
    z = ndtri(p)
    def integrando(x):
        familiar = math.sqrt(.10) * x
        densidad = math.exp(-x*x/2) / math.sqrt(2*math.pi)
        return ndtr((z-familiar)/math.sqrt(.90)) * densidad
    negativo, error1 = quad(integrando, -math.inf, 0, epsabs=1e-12, epsrel=1e-12)
    positivo, error2 = quad(integrando, 0, math.inf, epsabs=1e-12, epsrel=1e-12)
    return (.98*negativo + .82*positivo)/.90, (.98*error1+.82*error2)/.90


def esperanza_razon_finita(p):
    """E[aciertos retenidos / retenidos | retenidos > 0] para 80 familias.

    Integra por función generadora de los 128 indicadores de retención
    por familia. No se generan ni consultan observaciones.
    """
    z = ndtri(p)
    def qdens(x):
        return ndtr((z-math.sqrt(.10)*x)/math.sqrt(.90))*math.exp(-x*x/2)/math.sqrt(2*math.pi)
    qneg = 2*quad(qdens,-math.inf,0,epsabs=1e-12)[0]
    qpos = 2*quad(qdens,0,math.inf,epsabs=1e-12)[0]
    def peso(t):
        neg=.02+.98*t; pos=.18+.82*t
        generadora=.5*(neg**128+pos**128)
        return 80*.5*128*.98*(neg**127)*(generadora**79)
    fraccion=quad(peso,0,1,epsabs=1e-12,epsrel=1e-12)[0]
    prob_sin_lecturas=(.5*(.02**128+.18**128))**80
    fraccion /= 1-prob_sin_lecturas
    return fraccion*qneg+(1-fraccion)*qpos


def cotejar(data):
    errores, limites, fuera, centro_fuera = [], [], [], []
    def check(ok, msg):
        if not ok: errores.append(msg)
    def cerca(a, b):
        return math.isclose(a, b, rel_tol=1e-10, abs_tol=1e-12)
    check(len(data['blocks']) == 3, 'Número de bloques')
    for block in data['blocks']:
        p = block['p']; n = block['planned']
        cells = {c['scenario']: c for c in block['cells']}
        check(n == 20000 and set(cells) == {'base','heterogeneo','selectivo'} and len(block['cells']) == 3, f'{p}: celdas')
        for s, c in cells.items():
            tag = f'{s} p={p}'
            k = c['equivalent_count']; valid = c['valid']; inc = c['inconclusive']
            check(c['p'] == p and c['planned'] == n and valid + inc == n and 0 <= k <= valid, tag+': denominador')
            check(cerca(c['equivalence_rate'], k/n), tag+': tasa')
            check(cerca(c['equivalence_mcse'], math.sqrt((k/n)*(1-k/n)/n)), tag+': MCSE tasa')
            check(cerca(c['mean_missing_cells']+c['mean_retained_cells'], 10240), tag+': lecturas')
            check(cerca(c['mean_missing_rate'], c['mean_missing_cells']/10240), tag+': tasa pérdida')
            check(cerca(c['mean_retained_rate'], c['mean_retained_cells']/10240), tag+': tasa retención')
            check(cerca(c['mean_retained_rate_mcse'], c['mean_missing_rate_mcse']), tag+': MCSE complementos')
            check(cerca(c['bias_from_p'], c['mean_valid_retained_score']-p), tag+': sesgo')
            check(cerca(c['bias_from_p_mcse'], c['mean_valid_retained_score_mcse']), tag+': MCSE sesgo')
            for campo in ('mean_valid_retained_score_mcse','mean_estimated_se','mean_estimated_se_mcse','mean_missing_rate_mcse'):
                check(math.isfinite(c[campo]) and c[campo]>=0, tag+': '+campo)
            if p in (.4,.6):
                fallos = k+inc
                check(c['boundary_failure_count'] == fallos, tag+': fallos de frontera')
                cp = 1.0 if fallos == n else float(beta.ppf(1-ALFA,fallos+1,n-fallos))
                publicado = c['exact_cp_upper_simultaneous']; pasa = cp <= .05
                if not pasa: fuera.append((s,p))
                sentido = 'superior'
            elif p == .5:
                check(c['center_power_success_count'] == k, tag+': éxitos centro')
                cp = 0.0 if k == 0 else float(beta.ppf(ALFA,k,n-k+1))
                publicado = c['exact_cp_lower_simultaneous']; pasa = cp >= .90
                if not pasa: centro_fuera.append((s,p))
                sentido = 'inferior'
            else:
                raise ValueError('p no previsto')
            check(cerca(publicado, cp), tag+': cota publicada')
            check(c['gate_pass'] == pasa, tag+': resultado de regla')
            limites.append({'escenario':s,'p':p,'sentido':sentido,'k':fallos if p != .5 else k,
                            'publicado':publicado,'scipy':cp,'diferencia':cp-publicado})
        paired=block['paired']; a=paired['selectivo_only']; b=paired['heterogeneo_only']
        h=cells['heterogeneo']['equivalent_count']; s=cells['selectivo']['equivalent_count']
        check(paired['n_planned']==n and a>=0 and b>=0 and a+b<=n, f'{p}: discordancias')
        check(paired['discordant_total']==a+b and s-a==h-b and 0<=s-a<=n-a-b, f'{p}: márgenes emparejados')
        check(cerca(paired['difference_rate_selectivo_minus_heterogeneo'],(a-b)/n), f'{p}: diferencia emparejada')
        check(cerca(paired['difference_mcse'],math.sqrt((a+b-(a-b)**2/n)/(n*(n-1)))), f'{p}: MCSE emparejado')
    check(len(limites)==9 and len({(x['escenario'],x['p']) for x in limites})==9,'Cobertura de límites')
    gate=data['acceptance_gate']; pasa=not fuera and not centro_fuera
    check(gate['boundary_checks']==6 and gate['center_checks']==3, 'Conteo de reglas')
    check(gate['all_boundary_upper_bounds_le_0_05']==(not fuera), 'Regla de fronteras')
    check(gate['all_center_power_lower_bounds_ge_0_90']==(not centro_fuera), 'Regla de centro')
    check(gate['candidate_gate_passes']==pasa,'Regla conjunta')
    return {'limites':limites,'max_diferencia_limite':max(abs(v['diferencia']) for v in limites),
            'errores':errores,'fronteras_fuera':fuera,'centros_fuera':centro_fuera,'pasa':pasa}


def main():
    parser=argparse.ArgumentParser(description=__doc__); parser.add_argument('resultado',type=Path); args=parser.parse_args()
    data=json.loads(args.resultado.read_text(encoding='utf-8')); informe=cotejar(data)
    informe['proporcion_poblacional']={str(p):dict(zip(('valor','error_cuadratura'),proporcion_poblacional(p))) for p in (.4,.5,.6)}
    informe['esperanza_razon_finita']={str(p):esperanza_razon_finita(p) for p in (.4,.5,.6)}
    print(json.dumps(informe,ensure_ascii=False,indent=2)); return bool(informe['errores'])


if __name__=='__main__': raise SystemExit(main())
