"""Control aritmético independiente de P5. Sin simulación ni datos individuales."""
import argparse
import csv
from functools import lru_cache
import json
import math
from pathlib import Path
import re
from statistics import NormalDist


def wilson(k, n, alpha=0.05):
    if type(n) is not int or type(k) is not int or n < 1 or not 0 <= k <= n or not 0 < alpha < 1:
        raise ValueError('Conteo o nivel inválido')
    z=NormalDist().inv_cdf(1-alpha/2);p=k/n;d=1+z*z/n
    centro=(p+z*z/(2*n))/d
    margen=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return centro-margen,centro+margen


def clopper_superior(k, n, alpha):
    if type(n) is not int or type(k) is not int or n<1 or not 0<=k<=n or not 0<alpha<0.5:
        raise ValueError('Conteo o nivel inválido')
    if k==n:return 1.0
    # P_p(X <= k) = alpha. En el lado superior k está por debajo de la media.
    def acumulada(p):
        if p<=k/n:return 1.0
        if p>=1:return 0.0
        logp=(math.lgamma(n+1)-math.lgamma(k+1)-math.lgamma(n-k+1)
              +k*math.log(p)+(n-k)*math.log1p(-p))
        term=math.exp(logp);terms=[term]
        for j in range(k,0,-1):
            term*=j*(1-p)/((n-j+1)*p)
            terms.append(term)
        return math.fsum(terms)
    low,high=0.0,1.0
    for _ in range(70):
        mid=(low+high)/2
        if acumulada(mid)>alpha:low=mid
        else:high=mid
    return (low+high)/2


@lru_cache(maxsize=512)
def inversa_retenidas(n, perdida):
    if type(n) is not int or n<1 or not 0<=perdida<1:raise ValueError('Pérdida inválida')
    p=1-perdida
    if p==1:return 1/n
    # Pesos binomiales relativos a la moda evitan potencias diminutas.
    m=min(n,math.floor((n+1)*p)); numerator=[]; denominator=[]
    if m>0:numerator.append(1/m);denominator.append(1.0)
    weight=1.0
    for j in range(m,0,-1):
        weight*=j*(1-p)/((n-j+1)*p)
        if j-1>0:numerator.append(weight/(j-1));denominator.append(weight)
        if weight==0:break
    weight=1.0
    for j in range(m,n):
        weight*=(n-j)*p/((j+1)*(1-p))
        numerator.append(weight/(j+1));denominator.append(weight)
        if weight==0:break
    return math.fsum(numerator)/math.fsum(denominator)


def varianza(familias, cuestiones, lectores, rho_familia, rho_lector, perdida):
    if any(type(x) is not int or x<1 for x in (familias,cuestiones,lectores)):
        raise ValueError('Dimensiones inválidas')
    if not 0<=rho_familia<=1 or not 0<=rho_lector<=1 or rho_familia+rho_lector>1:
        raise ValueError('Correlaciones latentes inválidas')
    n=familias*cuestiones*lectores
    if n>1000000:raise ValueError('Presupuesto de cálculo excedido')
    inv=inversa_retenidas(n,perdida)
    if n==1:return 0.25
    g=lambda rho:math.asin(rho)/(2*math.pi)
    suma=(cuestiones*(lectores-1)*g(rho_familia)
          +cuestiones*(familias-1)*g(rho_lector)
          +(cuestiones-1)*g(rho_familia+rho_lector))
    cov_media=suma/(n-1)
    return cov_media+(0.25-cov_media)*inv


def potencia(se,margen,critico):
    if not all(math.isfinite(x) and x>0 for x in (se,margen,critico)):
        raise ValueError('Parámetros inválidos')
    corte=margen/se-critico
    return max(0.0,2*NormalDist().cdf(corte)-1)


@lru_cache(maxsize=128)
def primer_cruce(cuestiones,lectores,rho_familia,rho_lector,perdida,margen,critico,max_familias=10000):
    for f in range(1,max_familias+1):
        if potencia(math.sqrt(varianza(f,cuestiones,lectores,rho_familia,rho_lector,perdida)),margen,critico)>=0.9:
            return f
    return None


def obtener(patron,texto,nombre):
    m=re.search(patron,texto,re.MULTILINE)
    if not m:raise ValueError('No se localiza '+nombre+' con el formato esperado')
    return m


def analizar(paper,tabla):
    text=Path(paper).read_text(encoding='utf8')
    if '0,05 dividido entre seis' not in text or '20 000 réplicas por combinación' not in text:
        raise ValueError('Falta el nivel simultáneo o el presupuesto de simulación previsto')
    centro=float(obtener(r'diez puntos alrededor de ([\d,]+)',text,'centro').group(1).replace(',','.'))
    m=obtener(r'p ≤ ([\d,]+) como p ≥ ([\d,]+)',text,'márgenes')
    inferior,superior=(float(x.replace(',','.')) for x in m.groups())
    if abs(centro-(inferior+superior)/2)>1e-12 or abs((superior-inferior)/2-.1)>1e-12:
        raise ValueError('Centro o margen difiere del modelo analítico')
    margen=(superior-inferior)/2
    if '40 familias, dos cuestiones y doce lectores, para 960' not in text:
        raise ValueError('Dimensiones del piloto no reconocidas')
    critic=float(obtener(r'valor crítico de ([0-9,]+)',text,'crítico').group(1).replace(',','.'))
    inicial=obtener(r'declaró equivalencia (\d+) veces para p = 0,40, ([\d ]+) para p = 0,50 y (\d+) para p = 0,60',text,'conteos iniciales')
    n0=int(obtener(r'Con ([\d ]+) réplicas por punto',text,'réplicas iniciales').group(1).replace(' ',''))
    ks=[int(x.replace(' ','')) for x in inicial.groups()]
    estimados=[k/n0 for k in ks];intervalo=wilson(ks[2],n0)
    wilson_impreso=obtener(r'intervalo de Wilson del 95 %[^\n]*fue ([\d,]+) % a ([\d,]+) %',text,'intervalo Wilson')
    publicado_w=[float(x.replace(',','.'))/100 for x in wilson_impreso.groups()]
    tasa_impresa=float(obtener(r'En la última frontera la tasa fue ([\d,]+) %',text,'tasa inicial').group(1).replace(',','.'))/100
    errores_papel=[]
    if abs(tasa_impresa-estimados[2])>0.00005:errores_papel.append('tasa de la última frontera')
    if any(abs(a-b)>0.00005 for a,b in zip(intervalo,publicado_w)):errores_papel.append('intervalo de Wilson')
    lineas=re.findall(r'^\| (Base|Mayor variación entre lectores|Pérdida del 10 %) \| (\d+) \| (\d+) \| ([\d,]+) % \|$',text,re.MULTILINE)
    if len(lineas)!=3:raise ValueError('Tabla de fronteras ausente o ambigua')
    n=int(obtener(r'([\d ]+) réplicas por combinación de escenario y probabilidad',text,'réplicas de validación').group(1).replace(' ',''))
    limites=[]
    for nombre,a,b,c in lineas:
        cotas=[clopper_superior(int(x),n,0.05/6) for x in (a,b)]
        publicado=float(c.replace(',','.'))/100
        limites.append({'escenario':nombre,'conteos':[int(a),int(b)],'cotas':cotas,
                        'mayor_publicada':publicado,'diferencia':max(cotas)-publicado})
    normal=NormalDist(); umbral=margen/(critic+normal.inv_cdf(.95))
    limites_lectores={str(r):math.sqrt(math.asin(r)/(2*math.pi*12)) for r in (.1,.2)}
    min_lectores={str(r):math.floor((math.asin(r)/(2*math.pi))/umbral**2)+1 for r in (.1,.2)}
    se_impreso=obtener(r'límite del error estándar es ([\d,]+) con r = 0,10 y ([\d,]+) con r = 0,20',text,'límites de lectores')
    se_publicado=[float(x.replace(',','.')) for x in se_impreso.groups()]
    if any(abs(a-b)>0.0000051 for a,b in zip(limites_lectores.values(),se_publicado)):errores_papel.append('límites de error estándar')
    m=obtener(r'valor máximo de ([\d,]+) para alcanzar el 90 %',text,'umbral de error estándar')
    if abs(umbral-float(m.group(1).replace(',','.')))>0.0000051:errores_papel.append('umbral de error estándar')
    m=obtener(r'mínimos orientativos de (\d+) y (\d+) lectores',text,'mínimos de lectores')
    if list(min_lectores.values())!=[int(x) for x in m.groups()]:errores_papel.append('mínimos asintóticos de lectores')
    m=obtener(r'primer cruce aproximado de la meta en (\d+) familias en un escenario y (\d+) en el otro',text,'cruces de familias')
    cruces_papel=[int(x) for x in m.groups()]
    if 'Con 48 lectores y pérdida del 5 %' not in text:raise ValueError('Condiciones de la tabla no reconocidas')
    tabla_potencia=re.findall(r'^\| (Base|Mayor variación entre lectores|Pérdida del 10 %) \| ([\d,]+) % \| ([\d,]+) % \| ([\d,]+) % \|$',text,re.MULTILINE)
    if len(tabla_potencia)!=3 or any(float(x[3].replace(',','.'))!=90 for x in tabla_potencia):
        raise ValueError('Tabla de potencia o meta no reconocida')
    with Path(tabla).open(encoding='utf8',newline='') as stream:rows=list(csv.DictReader(stream))
    if not rows:raise ValueError('Tabla analítica vacía')
    errores={'intentos':0.,'retenciones_esperadas':0.,'varianza':0.,'error_estandar':0.,'potencia':0.,'limite_varianza':0.}
    cruzados={}; fallos=[]
    for i,row in enumerate(rows,2):
        f=int(row['families']);q=int(row['questions_per_family']);r=int(row['readers'])
        rf=float(row['rho_family']);rr=float(row['rho_reader']);loss=float(row['mcar_loss'])
        v=varianza(f,q,r,rf,rr,loss);se=math.sqrt(v); vl=math.asin(rr)/(2*math.pi*r)
        pares=[('intentos',f*q*r,float(row['attempted_reads'])),
               ('retenciones_esperadas',f*q*r*(1-loss),float(row['expected_retained_reads'])),
               ('varianza',v,float(row['variance_given_nonempty'])),('error_estandar',se,float(row['se_given_nonempty'])),
               ('potencia',potencia(se,margen,critic),float(row['power_normal_oracle_approx'])),
               ('limite_varianza',vl,float(row['limiting_variance_fixed_readers']))]
        for key,calculado,publicado in pares:
            if not math.isfinite(calculado) or not math.isfinite(publicado):raise ValueError('Valor no finito en la tabla')
            errores[key]=max(errores[key],abs(calculado-publicado))
        nombre=row['families_for_90pct_normal_oracle_approx']
        # Si el límite ya supera el umbral no se inicia una búsqueda sin cruce.
        if vl>=umbral**2: esperado=None
        else: esperado=primer_cruce(q,r,rf,rr,loss,margen,critic,2000)
        if nombre and esperado!=int(nombre):fallos.append({'linea':i,'cruce_publicado':nombre,'calculado':esperado})
        if not nombre and esperado is not None:fallos.append({'linea':i,'cruce_publicado':None,'calculado':esperado})
        if r==48 and loss==.05:cruzados[str(rr)]=esperado
    if [cruzados.get('0.1'),cruzados.get('0.2')]!=cruces_papel:errores_papel.append('cruces de familias del manuscrito')
    fallo=any(abs(x['diferencia'])>0.00000051 for x in limites) or any(v>1e-8 for v in errores.values()) or bool(fallos) or bool(errores_papel)
    return {'estado':'discrepancia' if fallo else 'coincide_en_controles',
            'entradas':{'paper_sha256':__import__('hashlib').sha256(Path(paper).read_bytes()).hexdigest(),
                        'tabla_sha256':__import__('hashlib').sha256(Path(tabla).read_bytes()).hexdigest()},
            'primer_ensayo':{'repeticiones':n0,'conteos':ks,'tasas':estimados,'wilson_95_ultimo':intervalo},
            'validacion':{'repeticiones_por_celda':n,'alpha_por_frontera':0.05/6,'fronteras':limites},
            'analitica':{'critico':critic,'centro':centro,'margen_ilustrativo':margen,'umbral_se':umbral,'se_limite_12':limites_lectores,
                         'minimo_lectores_asintotico':min_lectores,'filas_tabla':len(rows),'max_error_absoluto':errores,
                         'cruces_48_lectores_perdida_005':cruzados,'fallos_cruce':fallos,'fallos_en_manuscrito':errores_papel},
            'potencia_central_declarada_no_recalculada':tabla_potencia,
            'no_reproducido':['No se reconstruyen simulaciones, semillas, cuantiles de entrenamiento ni conteos de potencia central a partir de la tabla.',
                              'Las comprobaciones condicionan al generador, al crítico fijo y a las hipótesis declaradas; no son datos de lectores reales.']}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--paper',required=True,type=Path)
    parser.add_argument('--tabla',required=True,type=Path)
    args=parser.parse_args()
    try:r=analizar(args.paper,args.tabla)
    except (OSError,ValueError,KeyError,csv.Error) as exc:
        print(json.dumps({'estado':'no_evaluable','motivo':str(exc)},ensure_ascii=False));return 2
    print(json.dumps(r,ensure_ascii=False,indent=2));return 1 if r['estado']=='discrepancia' else 0


if __name__=='__main__':
    raise SystemExit(main())
