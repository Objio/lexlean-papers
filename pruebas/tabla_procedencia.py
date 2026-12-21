"""Publica el censo sin incorporar el texto de los documentos recibidos."""
import csv
import io
import json
from pathlib import Path
import sys
import unittest

RAIZ=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(RAIZ))
from conjeturas import procedencia as p
from pruebas import replica_pdf as replica


class Tabla(unittest.TestCase):
    def test_filas_sin_texto_y_coordenadas_reconstruibles(self):
        datos=p.navegador()
        contenido=replica.tabla(datos)
        filas=list(csv.DictReader(io.StringIO(contenido)))
        self.assertEqual(len(filas),240)
        self.assertEqual({k for k in filas[0]},
                         {"fila","perfil","premisas","estados","resultado","grupo","posicion","tamano","objetivos_sha256"})
        self.assertEqual(len({f["grupo"] for f in filas}),66)
        self.assertEqual(len({(f["grupo"],f["posicion"]) for f in filas}),240)
        self.assertTrue(all(0<=int(f["posicion"])<int(f["tamano"])<=16 for f in filas))
        self.assertEqual(len({f["objetivos_sha256"] for f in filas}),66)
        for i,(f,r) in enumerate(zip(filas,datos)):
            self.assertEqual(int(f["fila"]),i)
            self.assertEqual(f["resultado"],r["model_result"])
            self.assertEqual(f["perfil"],r["perfil"])
            self.assertEqual(f["premisas"].split("|"),r["positions"])
            self.assertEqual(json.loads(f["estados"]),r["estados"])
            self.assertEqual(f["objetivos_sha256"],p.huella(r["goals"].encode("utf8")))
        self.assertEqual((RAIZ/"evidencia/filas_procedencia.csv").read_bytes(),contenido.encode("utf8"))

    def test_rechaza_un_registro_ajeno_antes_de_lean(self):
        with self.assertRaises(ValueError):
            replica.cotejar([],[])
        with self.assertRaises(ValueError):
            replica.cotejar([{"resguardo":"#eval 1"}]*240,p.navegador())


if __name__=="__main__":
    unittest.main()
