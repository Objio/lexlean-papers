"""Controles exactos del contraste finito de quórum y mayoría."""
import unittest

from conjeturas import (
    aggregate, aggregate_linear, brute_block, descubrir_crecimiento,
    descubrir_periodo, informe, minimos_formula, observacion, predecir,
)


class ConteosTests(unittest.TestCase):
    def test_reproduce_corte_p4_con_oraculos_independientes(self):
        esperado = {
            "ternas": 6544, "quorum": 4760,
            "estricta_sin_quorum": 591, "inclusiva_sin_quorum": 698,
            "inclusiva_sin_quorum_positivos": 666,
            "diferencias_con_quorum": 90,
        }
        self.assertEqual(brute_block(1, 32), esperado)
        self.assertEqual(aggregate(32), esperado)
        self.assertEqual(aggregate_linear(32), esperado)

    def test_agregacion_rapida_por_bloques_y_fronteras(self):
        for n in range(0, 33):
            with self.subTest(n=n):
                self.assertEqual(aggregate(n), aggregate_linear(n))
        a, b = aggregate(32), aggregate(64)
        self.assertEqual({k: b[k]-a[k] for k in a}, brute_block(33, 64))
        self.assertEqual(aggregate(100_003), aggregate_linear(100_003))
        grande = aggregate(10**12)
        self.assertEqual(grande["inclusiva_sin_quorum"]-grande["inclusiva_sin_quorum_positivos"], 10**12)
        self.assertGreater(grande["ternas"], 10**30)

    def test_minimos_del_oraculo_y_periodos_descubiertos(self):
        muestras = {m: observacion(m)[1] for m in range(1, 33)}
        for m, valores in muestras.items():
            self.assertEqual(valores, minimos_formula(m))
        for clave, esperado in (("presentes", (2, 1)), ("inclusivo", (6, 2)), ("estricto", (6, 2))):
            with self.subTest(clave=clave):
                periodo = descubrir_periodo({m: v[clave] for m,v in muestras.items()})
                self.assertEqual((periodo["periodo"],periodo["incremento"]), esperado)
        self.assertNotEqual(minimos_formula(34+5)["estricto"], minimos_formula(34)["estricto"]+2)

    def test_crecimiento_descubierto_solo_en_busqueda(self):
        muestras = {m: aggregate(m)["ternas"] for m in range(1,33)}
        modelo = descubrir_crecimiento(muestras)
        self.assertEqual(modelo["grado"],3)
        self.assertEqual(modelo["periodo"],1)
        for m in (33,64,128,100_000,10**12):
            self.assertEqual(predecir(modelo,m),aggregate(m)["ternas"])
        incorrecto = {**modelo,"clases":[dict(modelo["clases"][0])]}
        incorrecto["clases"][0]["coeficientes"] = modelo["clases"][0]["coeficientes"][:2]
        self.assertNotEqual(predecir(incorrecto,33),aggregate(33)["ternas"])

    def test_informe_determinista_reserva_y_negativos(self):
        resultado = informe()
        self.assertEqual(resultado,informe())
        self.assertTrue(resultado["validado_finito"])
        self.assertEqual(resultado["exploracion"]["dominio_m"],[1,32])
        self.assertEqual(resultado["reserva"]["dominio_m"],[33,128])
        self.assertTrue(resultado["reserva"]["bloque_bruto"]["minimos_coinciden"])
        self.assertTrue(all(x["rechazado"] for x in resultado["controles_negativos"]))
        testigo = next(x for x in resultado["controles_negativos"] if x["nombre"]=="omitir_quorum")
        self.assertEqual(testigo["testigo"],{"m":32,"p":16,"v":16})
        self.assertEqual(resultado["formal"]["ruta"],"../formal/Quorum.lean")
        self.assertFalse(resultado["formal"]["compilado_en_este_ensayo"])

    def test_entradas_invalidas(self):
        for n in (-1,True,1.5):
            with self.assertRaises(ValueError): aggregate(n)
        with self.assertRaises(ValueError): minimos_formula(0)
        with self.assertRaises(ValueError): brute_block(0,32)


if __name__ == "__main__":
    unittest.main()
