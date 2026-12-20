"""Microdemostración declarativa; no es un kernel ni una norma jurídica."""
import json
import math
import operator
import sys

OPS = {'==': operator.eq, '!=': operator.ne, '>': operator.gt,
       '>=': operator.ge, '<': operator.lt, '<=': operator.le}
TIPOS = {'numero': (int, float), 'booleano': (bool,), 'texto': (str,)}


def es_tipo(valor, tipo):
    return type(valor) in TIPOS[tipo] and (tipo != 'numero' or math.isfinite(valor))


def resultado(estado, causa, hechos=None, reglas=None):
    return {'estado': estado, 'causa': causa, 'hechos': hechos or {},
            'reglas': reglas or [], 'explicacion': causa}


def validar(e):
    if not isinstance(e, dict) or set(e) != {'hechos', 'reglas', 'conclusion'}:
        raise ValueError('Se requieren hechos, reglas y conclusión.')
    hechos, reglas, conclusion = e['hechos'], e['reglas'], e['conclusion']
    if not isinstance(hechos, dict) or not hechos or not isinstance(reglas, list) or not reglas:
        raise ValueError('Hechos y reglas deben ser colecciones no vacías.')
    for nombre, hecho in hechos.items():
        if not isinstance(nombre, str) or not nombre or not isinstance(hecho, dict) or set(hecho) != {'tipo', 'valor'}:
            raise ValueError('Hecho mal formado.')
        tipo = hecho['tipo']
        if not isinstance(tipo, str) or tipo not in TIPOS or (hecho['valor'] is not None and not es_tipo(hecho['valor'], tipo)):
            raise ValueError('Tipo o valor de hecho inválido: ' + nombre)
    ids = {}
    for regla in reglas:
        if not isinstance(regla, dict) or set(regla) != {'id', 'acto', 'efecto', 'condiciones'}:
            raise ValueError('Regla mal formada.')
        ident, acto, efecto, condiciones = (regla[k] for k in ('id', 'acto', 'efecto', 'condiciones'))
        if not isinstance(ident, str) or not ident or ident in ids or not isinstance(acto, str) or not acto or efecto not in ('permite', 'prohibe') or not isinstance(condiciones, list) or not condiciones:
            raise ValueError('Identificador duplicado o regla inválida.')
        ids[ident] = regla
        for c in condiciones:
            if not isinstance(c, dict) or set(c) != {'hecho', 'operador', 'valor'} or not isinstance(c['hecho'], str) or c['hecho'] not in hechos or not isinstance(c['operador'], str) or c['operador'] not in OPS:
                raise ValueError('Condición inválida o hecho inexistente.')
            tipo = hechos[c['hecho']]['tipo']
            if not es_tipo(c['valor'], tipo) or (tipo != 'numero' and c['operador'] not in ('==', '!=')):
                raise ValueError('Comparación incompatible con el tipo de hecho.')
    if not isinstance(conclusion, dict) or set(conclusion) != {'acto', 'efecto', 'soporte'}:
        raise ValueError('Conclusión mal formada.')
    acto, efecto, soporte = (conclusion[k] for k in ('acto', 'efecto', 'soporte'))
    if not isinstance(acto, str) or not acto or efecto not in ('permite', 'prohibe') or not isinstance(soporte, list) or not soporte or any(not isinstance(i, str) or i not in ids for i in soporte) or len(set(soporte)) != len(soporte):
        raise ValueError('Conclusión o soporte inválido.')
    if any(ids[i]['acto'] != acto or ids[i]['efecto'] != efecto for i in soporte):
        raise ValueError('El soporte debe referirse al mismo acto y efecto.')
    return hechos, reglas, conclusion


def evaluar(expediente):
    try:
        hechos, reglas, conclusion = validar(expediente)
    except (ValueError, TypeError, KeyError) as exc:
        return resultado('invalido', 'Fallo estructural de compilación: ' + str(exc))
    evaluadas = {}
    for regla in reglas:
        valores = []
        for c in regla['condiciones']:
            valor = hechos[c['hecho']]['valor']
            valores.append(None if valor is None else OPS[c['operador']](valor, c['valor']))
        evaluadas[regla['id']] = False if False in valores else (None if None in valores else True)
    aplicables = [r for r in reglas if r['acto'] == conclusion['acto'] and evaluadas[r['id']] is True]
    if {r['efecto'] for r in aplicables} == {'permite', 'prohibe'}:
        ids = [r['id'] for r in aplicables]
        return resultado('conflicto_normativo', 'Reglas aplicables al mismo acto producen efectos opuestos; se requiere abstención.', hechos, ids)
    soporte = conclusion['soporte']
    if any(evaluadas[i] is False for i in soporte):
        return resultado('afirmacion_refutada', 'Al menos una regla invocada no se satisface con los hechos acreditados.', hechos, soporte)
    if any(evaluadas[i] is None for i in soporte):
        return resultado('falta_evidencia', 'Faltan hechos necesarios para evaluar el soporte; se requiere abstención.', hechos, soporte)
    inciertas = [r['id'] for r in reglas if r['acto'] == conclusion['acto']
                 and r['efecto'] != conclusion['efecto'] and evaluadas[r['id']] is None]
    if inciertas:
        return resultado('falta_evidencia', 'Una regla opuesta depende de hechos no acreditados; se requiere abstención.', hechos, soporte + inciertas)
    return resultado('afirmacion_respaldada', 'Los hechos acreditados satisfacen todas las reglas invocadas; no se detectó oposición aplicable.', hechos, soporte)


def main():
    if len(sys.argv) != 2:
        print('Uso: python -m demo_publica expediente.json (o - para entrada estándar)', file=sys.stderr)
        return 2
    try:
        if sys.argv[1] == '-':
            expediente = json.load(sys.stdin)
        else:
            with open(sys.argv[1], encoding='utf-8') as archivo:
                expediente = json.load(archivo)
        salida = evaluar(expediente)
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        salida = resultado('invalido', 'Fallo de lectura o JSON: ' + str(exc))
    print(json.dumps(salida, ensure_ascii=False, allow_nan=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
