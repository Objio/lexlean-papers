import copy
import json
from pathlib import Path
import unittest

from control_ensayo import evaluar_regla, resumir, reconstruir, comprobar_articulo

ROOT=Path(__file__).resolve().parent


class Ensayo(unittest.TestCase):
    def test_valor_indeterminado_tiene_prioridad_en_demo(self):
        regla={'A':'SI','B':'NO'}
        self.assertEqual(evaluar_regla(regla,{'A':'NO','B':'DESCONOCIDO'}),'ABSTENER')
        self.assertEqual(evaluar_regla(regla,{'A':'NO','B':'NO'}),'NO')
        self.assertEqual(evaluar_regla(regla,{'A':'SI','B':'NO'}),'SI')

    def test_denominadores_y_cero(self):
        vacio=resumir([])
        self.assertIsNone(vacio['cobertura'])
        self.assertIsNone(vacio['coincidencia_condicional'])
        self.assertIsNone(vacio['coincidencia_total'])

    def test_reconstruccion_y_contrafactual(self):
        d=json.loads((ROOT/'datos_sinteticos.json').read_text(encoding='utf8'))
        r=reconstruir(d)
        self.assertEqual((r['n_objetivos'],r['n_respondidas'],r['n_coincidencias']),(12,11,10))
        self.assertEqual((r['n_abstenciones'],r['n_discrepancias']),(1,1))
        self.assertEqual(r['contrafactual'],{'antes':'SI','despues':'NO','puntuado':False})

    def test_cambio_de_referencia_no_altera_prediccion(self):
        d=json.loads((ROOT/'datos_sinteticos.json').read_text(encoding='utf8'))
        a=reconstruir(d); e=copy.deepcopy(d)
        e['cadenas'][0]['referencias']['PRIMERA']['FONDO']='NO'
        b=reconstruir(e)
        self.assertEqual(a['predicciones'],b['predicciones'])
        self.assertNotEqual(a['n_coincidencias'],b['n_coincidencias'])

    def test_rechaza_valores_y_cadenas_repetidas(self):
        d=json.loads((ROOT/'datos_sinteticos.json').read_text(encoding='utf8'))
        e=copy.deepcopy(d);e['cadenas'][1]['id']=e['cadenas'][0]['id']
        with self.assertRaises(ValueError):reconstruir(e)
        with self.assertRaises(ValueError):evaluar_regla({'A':'SI'},{'A':'OTRO'})

    def test_articulo_publicado_y_dos_cadenas(self):
        articulo=(ROOT.parents[1]/"papers/P5.md").read_text(encoding="utf8")
        base=json.loads((ROOT/"datos_sinteticos.json").read_text(encoding="utf8"))
        resultado=reconstruir(base)
        self.assertEqual(comprobar_articulo(articulo,resultado),[])
        datos=copy.deepcopy(base)
        datos["cadenas"][1]["hechos"]["PRIMERA"]["PAGO_PROBADO"]="NO"
        con_pago=reconstruir(datos)
        self.assertEqual(con_pago["n_respondidas"],12)
        self.assertNotEqual(comprobar_articulo(articulo,con_pago),[])
        self.assertEqual([x for x in resultado["predicciones"] if x["etapa"]!="PRIMERA"],
                         [x for x in con_pago["predicciones"] if x["etapa"]!="PRIMERA"])

    def test_no_pasamos_una_respuesta_o_un_hecho_futuro_en_el_sobre(self):
        base=json.loads((ROOT/"datos_sinteticos.json").read_text(encoding="utf8"))
        for nombre in ("CONFIRMACION","ERROR_DERECHO_ACREDITADO"):
            datos=copy.deepcopy(base)
            datos["cadenas"][0]["hechos"]["PRIMERA"][nombre]="SI"
            with self.assertRaises(ValueError):reconstruir(datos)

    def test_tabla_cifras_y_deteccion_alteracion(self):
        text='| Cobertura | 11 respuestas | 12 objetivos | 11/12 |\n| Coincidencia entre respuestas | 10 coincidencias | 11 respuestas | 10/11 |\n| Coincidencia sobre el programa completo | 10 coincidencias | 12 objetivos | 10/12 |'
        r={'n_objetivos':12,'n_respondidas':11,'n_coincidencias':10}
        self.assertEqual(comprobar_articulo(text,r),[])
        self.assertTrue(comprobar_articulo(text.replace('10/11','9/11'),r))


if __name__=='__main__':unittest.main()
