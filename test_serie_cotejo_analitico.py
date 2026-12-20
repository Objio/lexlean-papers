from pathlib import Path
from copy import deepcopy
import unittest
import json
import math
try:
    from papers.serie.potencia.cotejo_analitico import cotejar, proporcion_poblacional, esperanza_razon_finita
except ModuleNotFoundError as exc:
    if exc.name != "scipy":
        raise
    SCIPY = False
else:
    SCIPY = True

SOURCE = Path(__file__).resolve().parent / 'papers' / 'serie' / 'potencia' / 'resultado_candidato.json'


@unittest.skipUnless(SCIPY, "Este segundo cálculo requiere SciPy")
class Revision(unittest.TestCase):
    def test_limites_y_conteos_reales(self):
        data = json.loads(SOURCE.read_text(encoding='utf-8'))
        informe = cotejar(data)
        self.assertEqual(len(informe['limites']), 9)
        self.assertLess(informe['max_diferencia_limite'], 1e-10)
        self.assertEqual(informe['errores'], [])
        self.assertEqual(informe['fronteras_fuera'], [('selectivo', 0.4)])
        self.assertFalse(informe['pasa'])

    def test_cuadratura_selectiva(self):
        exacto_central = .5 + (.16/1.8)*math.asin(math.sqrt(.1))/math.pi
        self.assertAlmostEqual(proporcion_poblacional(.5)[0], exacto_central, places=13)
        for p in (.4, .5, .6):
            q, error = proporcion_poblacional(p)
            self.assertGreater(q, p)
            self.assertLess(error, 1e-9)
            finita = esperanza_razon_finita(p)
            self.assertGreater(finita, p)
            self.assertLess(finita, q)

    def test_detecta_limite_y_discordancias_alteradas(self):
        original = json.loads(SOURCE.read_text(encoding='utf-8'))
        data = deepcopy(original)
        data['blocks'][0]['cells'][0]['exact_cp_upper_simultaneous'] += .001
        self.assertTrue(any('cota publicada' in x for x in cotejar(data)['errores']))
        data = deepcopy(original)
        data['blocks'][0]['paired']['discordant_total'] += 1
        self.assertTrue(any('márgenes emparejados' in x for x in cotejar(data)['errores']))

if __name__ == '__main__': unittest.main()
