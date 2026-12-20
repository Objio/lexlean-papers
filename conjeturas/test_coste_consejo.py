"""Contrastes cerrados del protocolo de voto presidencial. Sin red."""
import hashlib
import json
from itertools import product
from pathlib import Path
import unittest

import consejo as c
from coste_consejo import resumen_coste, agrupar, frontera, reproducir, observar

RAIZ = Path(__file__).resolve().parents[1]
ESPERADOS = {
    "umbral": [(0, 0)],
    "amplio": [(0, 280), (70, 245), (140, 210), (420, 70), (490, 35), (560, 0)],
    "restringido": [(0, 70), (70, 35), (140, 0)],
}


def sin_poda(grupos):
    candidatos = set()
    for acciones in product((False, True, None), repeat=len(grupos)):
        a = e = 0
        for accion, (neg, pos) in zip(acciones, grupos):
            if accion is None:
                a += neg + pos
            elif accion:
                e += neg
            else:
                e += pos
        candidatos.add((a, e))
    return sorted((a, e) for a, e in candidatos if not any(
        b <= a and d <= e and (a, e) != (b, d) for b, d in candidatos
    ))


class CosteConsejo(unittest.TestCase):
    def test_protocolo(self):
        sha = hashlib.sha256((RAIZ / "plan/desempate-v1.json").read_bytes()).hexdigest()
        self.assertEqual(sha, "109eb138d73beb496d5f195073076575ef1c413f5b1023583e7f59714193ded7")
        self.assertEqual(resumen_coste()["plan_sha256"], sha)

    def test_predicciones_y_testigos(self):
        for regla in c.REGLAS:
            for completa in (False, True):
                with self.subTest(regla=regla, completa=completa):
                    grupos = agrupar(regla, completa)
                    self.assertEqual(len(grupos), 144 if completa else 88)
                    self.assertEqual(sum(sum(g) for g in grupos.values()), 8748)
                    observada = frontera(grupos)
                    self.assertEqual(list(observada), [(0,0)] if completa else ESPERADOS[regla])
                    for punto, politica in observada.items():
                        self.assertEqual(reproducir(regla, completa, politica), punto)
                        self.assertEqual(set(politica), set(grupos))

    def test_omitido_y_recuperado(self):
        p = c.Perfil(2, True, (c.SI,c.SI,c.NO,c.NO,c.NO,c.AUSENTE,c.AUSENTE))
        q = c.intercambiar_presidencia(p, 2)
        self.assertEqual(observar(p, False), observar(q, False))
        self.assertNotEqual(observar(p, True), observar(q, True))
        self.assertNotEqual(c.evaluar(p).amplio, c.evaluar(q).amplio)
        self.assertEqual(c.evaluar(p).restringido, c.evaluar(q).restringido)
        self.assertNotEqual(observar(p, False), observar(c.invertir_presidencia(p), False))

    def test_dominio_cerrado(self):
        with self.assertRaises(ValueError):
            agrupar("cualquiera", False)
        with self.assertRaises(ValueError):
            agrupar("umbral", 1)
        for grupos in ({}, {(1,): (0,0)}, {(1,): (True,1)}, {(1,): (-1,2)}):
            with self.assertRaises(ValueError):
                frontera(grupos)
        for error in ("sin_clave", "clave_ajena", "accion_numerica"):
            politica = frontera(agrupar("amplio", False))[(0,280)].copy()
            if error == "sin_clave":
                politica.pop(next(iter(politica)))
            elif error == "clave_ajena":
                politica[(0,0,0)] = True
            else:
                politica[next(iter(politica))] = 1
            with self.assertRaises(ValueError):
                reproducir("amplio", False, politica)

    def test_poda_contra_enumeracion_bruta_no_equilibrada(self):
        muestras = [(1,0), (0,2), (2,1), (3,1), (2,2)]
        for n in range(1,5):
            for serie in product(muestras,repeat=n):
                calculado = frontera({(i,):s for i,s in enumerate(serie)})
                self.assertEqual(list(calculado),sin_poda(serie))

    def test_recibos(self):
        for resultado,nombre in [(c.resumen(),"consejo"), (resumen_coste(),"coste-consejo")]:
            texto=json.dumps(resultado,ensure_ascii=False,sort_keys=True,indent=2)+"\n"
            self.assertEqual((RAIZ/f"evidencia/{nombre}.json").read_bytes(),texto.encode("utf8"))


if __name__ == "__main__":
    unittest.main()
