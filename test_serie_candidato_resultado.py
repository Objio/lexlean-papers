"""Comprobación reproducible sobre los agregados publicados, sin sorteos."""
from copy import deepcopy
import unittest

from papers.serie.potencia import contraste_candidato as cc


class ResultadosDelCandidato(unittest.TestCase):
    def test_referencia(self):
        data = cc.leer()
        r = cc.contrastar(data)
        self.assertEqual(r['celdas'],9)
        self.assertEqual(r['replicas_emparejadas'],60_000)
        self.assertEqual(r['inconclusas'],0)
        self.assertEqual(r['incumplidas'],[('selectivo',0.4)])
        self.assertFalse(r['cumple'])
        self.assertAlmostEqual(r['potencia_minima'],0.913)
        self.assertAlmostEqual(r['maxima_cota_error'],0.056479024192137496)

    def test_rechaza_omision_duplicacion_y_cambio_de_semilla(self):
        for mutate in (lambda b:b.pop(),lambda b:b.append(deepcopy(b[0])),
                       lambda b:b[0].__setitem__('seed',13050102),
                       lambda b:b[2]['cells'].pop(),
                       lambda b:b[0]['cells'].append(deepcopy(b[0]['cells'][1]))):
            data = cc.leer()
            mutate(data['blocks'])
            with self.assertRaises(ValueError):
                cc.contrastar(data)

    def test_no_permite_inflar_potencia_ni_cambiar_denominadores(self):
        for field,value in (('equivalent_count',1050),('inconclusive',1),('gate_pass',True),
                            ('mean_missing_rate',.15),('equivalence_rate',.051),
                            ('bias_from_p',0.),('mean_estimated_se',float('inf')),
                            ('exact_cp_upper_simultaneous',.049),
                            ('mean_retained_rate_mcse',-1.0),('valid',True)):
            with self.subTest(field=field), self.assertRaises(ValueError):
                d = cc.leer()
                d['blocks'][0]['cells'][2][field] = value
                cc.contrastar(d)

    def test_preserva_emparejamiento_y_decision(self):
        for field in ('heterogeneo_only','selectivo_only','discordant_total','difference_mcse',
                      'difference_rate_selectivo_minus_heterogeneo'):
            with self.subTest(field=field), self.assertRaises(ValueError):
                d = cc.leer()
                d['blocks'][2]['paired'][field] += 1
                cc.contrastar(d)
        for field in ('human_subjects','observations_persisted'):
            with self.assertRaises(ValueError):
                d = cc.leer()
                d[field] = True
                cc.contrastar(d)
        d = cc.leer()
        d['acceptance_gate']['candidate_gate_passes'] = True
        with self.assertRaises(ValueError):
            cc.contrastar(d)

    def test_exige_motor_fijado(self):
        d = cc.leer()
        d['candidate_code_sha256'] = '0'*64
        with self.assertRaises(ValueError):
            cc.contrastar(d)


if __name__ == "__main__":
    unittest.main()
