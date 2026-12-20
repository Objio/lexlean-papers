import unittest
import json
from contextlib import redirect_stdout
from io import StringIO
from papers.serie.potencia.simulador import Config, analizar, simular, wilson, generar


class PotenciaTest(unittest.TestCase):
    def test_reproducible(self):
        cfg = Config(familias=12, cuestiones=2, lectores=8, repeticiones=20, semilla=17)
        self.assertEqual(simular(cfg), simular(cfg))

    def test_extremos_y_intervalo(self):
        self.assertEqual(wilson(0, 10)[0], 0.0)
        self.assertEqual(wilson(10, 10)[1], 1.0)
        self.assertEqual(generar(Config(familias=3, cuestiones=2, lectores=3, perdida=1), 1), [])
        self.assertIsNone(analizar([], 0.1, 0.05)["equivalente"])

    def test_limites_y_singularidad(self):
        with self.assertRaises(ValueError):
            Config(rho_familia=0.7, rho_lector=0.4).validar()
        with self.assertRaises(ValueError):
            Config(margen=0).validar()
        data = [(f, r, 1) for f in range(4) for r in range(4)]
        self.assertIsNone(analizar(data, 0.1, 0.05)["equivalente"])

    def test_alpha_y_limites_estrictos(self):
        from papers.serie.potencia.simulador import decision_tost
        self.assertTrue(decision_tost(0.5, 0.01, 0.1, 0.05))
        self.assertFalse(decision_tost(0.6, 0, 0.1, 0.05))
        self.assertFalse(decision_tost(0.5, 0.1, 0.1, 0.05))

    def test_varianza_cruzada_manual_y_permutacion(self):
        # 5×5: 16 aciertos; sumas por familia y lector: 13.5 cada una;
        # intersección: 6.0; inclusión-exclusión = 21 / 625.
        data = [(f, r, int(f < 2 or r < 2)) for f in range(5) for r in range(5)]
        result = analizar(data, .1, .05)
        self.assertAlmostEqual(result["p"], 16 / 25)
        self.assertAlmostEqual(result["se"] ** 2, 21 / 625)
        reverse = analizar(list(reversed(data)), .1, .05)
        self.assertAlmostEqual(result["se"], reverse["se"])
        self.assertEqual(result["equivalente"], reverse["equivalente"])

    def test_perdida_completa_no_desaparece_del_denominador(self):
        cfg = Config(familias=4, lectores=3, cuestiones=1, perdida=1, repeticiones=12)
        result = simular(cfg)
        self.assertEqual(result["inconclusas"], 12)
        self.assertEqual(result["motivos_inconclusos"], {"sin_observaciones": 12})
        self.assertEqual(result["aceptaciones"], 0)
        self.assertEqual(result["tasa_declaracion_equivalencia"], 0)
        self.assertGreater(result["intervalo_mc_95_wilson"][1], 0)

    def test_simulacion_marginal_y_datos_validos(self):
        sample = generar(Config(familias=100, lectores=100, cuestiones=1, rho_familia=0, rho_lector=0, perdida=0), 71)
        self.assertEqual(len(sample), 10000)
        self.assertAlmostEqual(sum(y for _, _, y in sample) / len(sample), .5, delta=.025)
        with self.assertRaises(ValueError):
            analizar([(1, 1, 2)], .1, .05)

    def test_cli_json_y_semillas_por_punto(self):
        from papers.serie.potencia.simulador import main
        output = StringIO()
        with redirect_stdout(output):
            main(["--familias", "3", "4", "--lectores", "3", "--repeticiones", "3", "--semilla", "19"])
        result = json.loads(output.getvalue())
        self.assertEqual([row["supuestos"]["semilla"] for row in result["curva"]], [19, 20])
        self.assertTrue(all(row["estado"] == "solo_piloto_sintetico_no_confirmatorio" for row in result["curva"]))
