import unittest
from collections import Counter
from math import factorial

from consejo import (
    SI, NO, AUSENTE, Perfil, Clase, perfiles, clases, evaluar,
    evaluar_clase, clase_de, multiplicidad, intercambiar_presidencia,
    invertir_presidencia, vecinos_una_posicion, resumen,
)


class ContrasteConsejo(unittest.TestCase):
    def test_dominio_y_recuentos_publicados(self):
        rows = list(perfiles())
        self.assertEqual(len(rows), 8748)
        self.assertEqual(len(set(rows)), 8748)
        resultados = [evaluar(p) for p in rows]
        self.assertEqual(sum(r.quorum for r in resultados), 2752)
        self.assertEqual([sum(getattr(r, k) for r in resultados)
                          for k in ('umbral', 'amplio', 'restringido')], [536, 816, 606])
        patrones = Counter((r.umbral, r.amplio, r.restringido) for r in resultados)
        self.assertEqual(patrones, {(False, False, False): 7932, (True, True, True): 536,
                                   (False, True, True): 70, (False, True, False): 210})

    def test_caracterizacion_exhaustiva_independiente_de_la_implementacion(self):
        discrepantes = []
        for p in perfiles():
            r = evaluar(p)
            self.assertLessEqual(r.umbral, r.restringido)
            self.assertLessEqual(r.restringido, r.amplio)
            esperado = p.convocatoria == 2 and p.presidencia and Counter(p.otros) == {SI: 2, NO: 3, AUSENTE: 2}
            self.assertEqual(r.amplio and not r.restringido, esperado)
            if esperado:
                discrepantes.append(p)
        self.assertEqual(len(discrepantes), 210)
        self.assertEqual({clase_de(p) for p in discrepantes}, {Clase(2, True, 2, 3, 2)})

    def test_simetria_y_multiplicidad(self):
        observadas = Counter(clase_de(p) for p in perfiles())
        self.assertEqual(len(observadas), 144)
        esperado = {c: factorial(7) // (factorial(c.si_otros) * factorial(c.no_otros) * factorial(c.ausentes))
                    for c in clases()}
        self.assertEqual(observadas, esperado)
        for c, peso in esperado.items():
            self.assertEqual(multiplicidad(c), peso)
        for p in perfiles():
            self.assertEqual(evaluar(p), evaluar_clase(clase_de(p)))
        self.assertEqual(sum(esperado.values()), 8748)
        self.assertEqual(sum(evaluar_clase(c).quorum for c in clases()), 58)
        self.assertEqual([sum(getattr(evaluar_clase(c), k) for c in clases())
                          for k in ('umbral', 'amplio', 'restringido')], [22, 25, 24])

    def test_minima_variacion_presidencial_y_totales_conservados(self):
        origenes = [p for p in perfiles() if evaluar(p).amplio and not evaluar(p).restringido]
        aristas = set()
        destinos = set()
        for p in origenes:
            flip = invertir_presidencia(p)
            self.assertEqual(sum(x != y for x, y in zip((p.presidencia, *p.otros), (flip.presidencia, *flip.otros))), 1)
            self.assertFalse(evaluar(flip).amplio)
            self.assertNotEqual(evaluar(flip).si, evaluar(p).si)
            self.assertFalse(any(evaluar(q).presentes == evaluar(p).presentes and evaluar(q).si == evaluar(p).si
                                 for q in vecinos_una_posicion(p)))
            for i, voto in enumerate(p.otros):
                if voto != NO:
                    continue
                q = intercambiar_presidencia(p, i)
                self.assertEqual((evaluar(q).presentes, evaluar(q).si, evaluar(q).no), (6, 3, 3))
                self.assertFalse(evaluar(q).amplio)
                self.assertFalse(evaluar(q).restringido)
                self.assertEqual(sum(x != y for x, y in zip((p.presidencia, *p.otros), (q.presidencia, *q.otros))), 2)
                aristas.add((p, q))
                destinos.add(q)
        self.assertEqual((len(aristas), len(destinos)), (630, 210))

    def test_controles_negativos_de_dominio_y_predicado(self):
        for args in [(0, True, (SI,)*7), (True, True, (SI,)*7),
                     (1, 1, (SI,)*7), (1, True, (SI,)*6), (1, False, ('abstencion',)*7)]:
            with self.subTest(args=args), self.assertRaises((TypeError, ValueError)):
                Perfil(*args)
        with self.assertRaises(ValueError):
            Clase(2, True, 2, 3, 1)
        # Eliminar quórum produce un falso positivo incluso con cinco favorables.
        p = Perfil(1, True, (SI, SI, SI, SI, AUSENTE, AUSENTE, AUSENTE))
        self.assertGreaterEqual(evaluar(p).si, 5)
        self.assertFalse(evaluar(p).umbral)
        # Quitar identidad presidencial no es válido para un empate.
        empate = Perfil(2, True, (SI, SI, NO, NO, NO, AUSENTE, AUSENTE))
        self.assertTrue(evaluar(empate).amplio)
        self.assertFalse(evaluar(intercambiar_presidencia(empate, 2)).amplio)
        with self.assertRaises(ValueError):
            intercambiar_presidencia(empate, 5)

    def test_agregados_reproducibles(self):
        r = resumen()
        self.assertEqual(r, resumen())
        self.assertEqual(r['multiplicidades']['perfiles'], 8748)
        self.assertEqual(r['multiplicidades']['clases'], 144)
        self.assertEqual(r['variacion_presidencial']['pares_flip'], 4374)
        self.assertEqual(r['variacion_presidencial']['cambian_predicado'],
                         {'umbral': 280, 'amplio': 560, 'restringido': 350})
        self.assertEqual(r['variacion_presidencial']['cambian_discrepancia'], 210)
        self.assertEqual(r['variacion_presidencial']['minimo_cambios_con_totales_fijos'], 2)
        self.assertEqual(r['variacion_presidencial']['origenes_por_distancia_minima'], {2: 210})
        self.assertEqual(r['colapso_sin_identidad']['clases'], 88)
        self.assertEqual(r['colapso_sin_identidad']['clases_mixtas'],
                         {'umbral': 0, 'amplio': 3, 'restringido': 2})


if __name__ == "__main__":
    unittest.main()
