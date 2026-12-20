from pathlib import Path
import tempfile

RAIZ=Path(__file__).resolve().parents[2]
P5=RAIZ/"papers/P5.md"
TABLA=RAIZ/"evidencia/potencia/ejemplo_analitico.csv"
HISTORICO=RAIZ/"papers/serie/potencia"
import unittest

from agregados_p5 import comprobar_metrica, comprobar_semillas, validar_archivos


class Agregados(unittest.TestCase):
    def test_metrica_cerrada_y_alteraciones(self):
        self.assertEqual(comprobar_metrica({'count':0,'denominator_valid':10,'rate':0,'mcse':0,
                                           'wilson95_mc_interval':[0,0.2775327998628892]}),[])
        bad={'count':0,'denominator_valid':10,'rate':0.2,'mcse':0,
             'wilson95_mc_interval':[0,0.2775327998628892]}
        self.assertTrue(comprobar_metrica(bad))
        bad['rate']=float('nan')
        self.assertTrue(comprobar_metrica(bad))

    def test_semillas_repetidas(self):
        self.assertEqual(comprobar_semillas([10,11],[20,21],3),[])
        self.assertTrue(comprobar_semillas([10,11],[11,21],3))
        self.assertTrue(comprobar_semillas([10,10],[20,21],3))
        self.assertTrue(comprobar_semillas([10.0,11],[20,21],3))

    def test_corte_historico(self):
        resultado=validar_archivos(Path(HISTORICO),Path(P5),Path(TABLA))
        self.assertEqual(resultado['errores'],[])
        self.assertEqual(resultado['celdas_validacion'],9)
        self.assertEqual(resultado['celdas_entrenamiento'],6)


if __name__ == '__main__':
    unittest.main()
