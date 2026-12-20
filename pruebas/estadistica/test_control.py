import math
import unittest
from pathlib import Path
import tempfile

RAIZ=Path(__file__).resolve().parents[2]
P5=RAIZ/"papers/P5.md"
TABLA=RAIZ/"evidencia/potencia/ejemplo_analitico.csv"
HISTORICO=RAIZ/"papers/serie/potencia"

from control_p5 import clopper_superior, wilson, varianza, potencia, primer_cruce, analizar


class Control(unittest.TestCase):
    def test_wilson_publicado(self):
        lo, hi = wilson(188, 3000)
        self.assertAlmostEqual(lo, 0.0545, delta=0.00008)
        self.assertAlmostEqual(hi, 0.0719, delta=0.00008)

    def test_clopper_caso_cerrado_y_tabla(self):
        self.assertAlmostEqual(clopper_superior(0, 10, 0.05), 1-math.pow(0.05, 1/10), places=11)
        for k, esperado in [(529,0.029292),(168,0.010076),(554,0.030603)]:
            self.assertAlmostEqual(clopper_superior(k, 20000, 0.05/6), esperado, delta=0.00000051)
        self.assertEqual(clopper_superior(10,10,0.05),1)

    def test_varianza_independiente_y_unico(self):
        self.assertAlmostEqual(varianza(2,2,3,0,0,0),0.25/12,places=13)
        self.assertAlmostEqual(varianza(1,1,1,0.1,0.2,0.95),0.25,places=13)
        with self.assertRaises(ValueError): varianza(2,2,2,0.9,0.2,0.05)
        with self.assertRaises(ValueError): varianza(2,2,2,0.1,0.1,1)

    def test_potencia_y_cruces(self):
        self.assertEqual(potencia(1.0,0.1,1.9547584218976588),0)
        self.assertAlmostEqual(potencia(0.028123697588010997,0.1,1.9547584218976588),0.890614617998962,places=12)
        self.assertEqual(primer_cruce(2,48,0.1,0.1,0.05,0.1,1.9547584218976588),42)
        self.assertEqual(primer_cruce(2,48,0.1,0.2,0.05,0.1,1.9547584218976588),175)

    def test_detecta_intervalo_impreso_alterado(self):
        fuente=Path(P5).read_text(encoding='utf8')
        self.assertIn('5,45 % a 7,19 %', fuente)
        copia=Path(self.enterContext(tempfile.TemporaryDirectory()))/'paper_control.md'
        copia.write_text(fuente.replace('5,45 % a 7,19 %','5,45 % a 8,19 %'),encoding='utf8')
        self.assertEqual(analizar(copia,TABLA)['estado'],'discrepancia')

    def test_no_suponer_centro_distinto(self):
        fuente=Path(P5).read_text(encoding='utf8')
        self.assertIn('diez puntos alrededor de 0,50', fuente)
        copia=Path(self.enterContext(tempfile.TemporaryDirectory()))/'paper_control.md'
        copia.write_text(fuente.replace('diez puntos alrededor de 0,50','diez puntos alrededor de 0,55'),encoding='utf8')
        with self.assertRaises(ValueError):analizar(copia,TABLA)

    def test_rechaza_nan_en_tabla(self):
        import csv
        tabla=Path(self.enterContext(tempfile.TemporaryDirectory()))/'tabla_control.csv'
        with Path(TABLA).open(encoding='utf8',newline='') as f:
            lector=csv.DictReader(f);fields=lector.fieldnames;rows=list(lector)
        rows[0]['variance_given_nonempty']='nan'
        with tabla.open('w',encoding='utf8',newline='') as f:
            w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
        with self.assertRaises(ValueError):analizar(P5,tabla)


if __name__ == '__main__':
    unittest.main()
