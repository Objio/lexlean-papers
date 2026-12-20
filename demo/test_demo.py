import copy
from pathlib import Path
import json
import subprocess
import sys
import unittest

from demo_publica import evaluar


def expediente():
    return {
        'hechos': {'votos': {'tipo': 'numero', 'valor': 5}},
        'reglas': [
            {'id': 'R5', 'acto': 'aprobar', 'efecto': 'permite',
             'condiciones': [{'hecho': 'votos', 'operador': '>=', 'valor': 5}]},
            {'id': 'RIA', 'acto': 'aprobar', 'efecto': 'permite',
             'condiciones': [{'hecho': 'votos', 'operador': '>', 'valor': 5}]},
        ],
        'conclusion': {'acto': 'aprobar', 'efecto': 'permite', 'soporte': ['RIA']},
    }


class DemoTest(unittest.TestCase):
    def test_umbral_y_respaldo(self):
        e = expediente()
        r = evaluar(e)
        self.assertEqual(r['estado'], 'afirmacion_refutada')
        self.assertIn('RIA', r['reglas'])
        e['conclusion']['soporte'] = ['R5']
        self.assertEqual(evaluar(e)['estado'], 'afirmacion_respaldada')

    def test_conflicto_solo_mismo_acto_y_reglas_aplicables(self):
        e = expediente()
        e['reglas'].append({'id': 'PROHIBICION', 'acto': 'aprobar', 'efecto': 'prohibe',
                            'condiciones': [{'hecho': 'votos', 'operador': '==', 'valor': 5}]})
        r = evaluar(e)
        self.assertEqual(r['estado'], 'conflicto_normativo')
        self.assertEqual(set(r['reglas']), {'R5', 'PROHIBICION'})
        e['reglas'][-1]['acto'] = 'otro'
        self.assertEqual(evaluar(e)['estado'], 'afirmacion_refutada')

    def test_falta_evidencia_no_es_refutacion(self):
        e = expediente()
        e['hechos']['votos']['valor'] = None
        self.assertEqual(evaluar(e)['estado'], 'falta_evidencia')

    def test_oposicion_indeterminada_impide_respaldo(self):
        e = expediente()
        e['hechos']['aviso'] = {'tipo': 'booleano', 'valor': None}
        e['conclusion']['soporte'] = ['R5']
        e['reglas'].append({'id': 'PROHIBICION', 'acto': 'aprobar', 'efecto': 'prohibe',
                            'condiciones': [{'hecho': 'aviso', 'operador': '==', 'valor': True}]})
        r = evaluar(e)
        self.assertEqual(r['estado'], 'falta_evidencia')
        self.assertIn('PROHIBICION', r['reglas'])

    def test_estructura_y_referencias_invalidas(self):
        for cambiar in (
            lambda e: e['conclusion'].update(soporte=['NO_EXISTE']),
            lambda e: e['reglas'][0]['condiciones'][0].update(operador='exec'),
            lambda e: e['hechos']['votos'].update(valor=True),
            lambda e: e['reglas'].append(copy.deepcopy(e['reglas'][0])),
            lambda e: e['conclusion'].update(soporte=[]),
        ):
            e = expediente()
            cambiar(e)
            self.assertEqual(evaluar(e)['estado'], 'invalido')

    def test_cli_json(self):
        p = subprocess.run([sys.executable, '-B', '-m', 'demo_publica', '-'],
                           cwd=Path(__file__).resolve().parent, input=json.dumps(expediente()),
                           encoding="utf8", capture_output=True)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(json.loads(p.stdout)['estado'], 'afirmacion_refutada')


if __name__ == '__main__':
    unittest.main()
