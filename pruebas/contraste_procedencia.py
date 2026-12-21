"""El test contrasta ejecuciones de Node y un segundo programa posicional sin Lean."""
import copy
import unittest
from conjeturas import procedencia as p


class Contraste(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.web = p.navegador()
        cls.datos = p.enumerar()
        cls.informe = p.contrastar(cls.web, cls.datos)

    def test_particiones_y_cotas_exploratorias(self):
        self.assertEqual(len(self.web), 240)
        self.assertEqual(len(self.datos), 240)
        self.assertEqual(self.informe["resultados"], {"open":102,"blocked":129,"supported":9})
        for nombre, esperadas in (("G",(66,174,232,4)),("GP",(111,129,200,3)),
                                  ("GM",(148,92,176,2)),("GPM",(240,0,0,0))):
            f=self.informe["proyecciones"][nombre]
            self.assertEqual(tuple(f[c] for c in ("clases","errores_minimos","abstenciones_minimas","bits")),esperadas)
            self.assertEqual(sum(int(k)*v for k,v in f["histograma"].items()),240)

    def test_cambio_de_asignacion_o_de_traza_se_detecta(self):
        for clave in ("model_result","positions","trace","goals","estados","perfil"):
            c=copy.deepcopy(self.web)
            c[0][clave]=None
            with self.subTest(clave=clave),self.assertRaises(ValueError):
                p.contrastar(c,self.datos)
        for cambio in (self.web[:-1], self.web[::-1], self.web+[self.web[-1]]):
            with self.assertRaises(ValueError):
                p.contrastar(cambio,self.datos)
        copia=copy.deepcopy(self.web)
        copia[0]["trace"][0]["assumed"]=1
        with self.assertRaises(ValueError):
            p.contrastar(copia,self.datos)

    def test_igual_histograma_no_garantiza_la_misma_particion(self):
        a=[1,1,2,2]
        b=[1,2,1,2]
        self.assertEqual(p.medir(a)["histograma"],p.medir(b)["histograma"])
        self.assertNotEqual(p.particion(a),p.particion(b))
        self.assertEqual(p.particion(a),p.particion(["x","x","y","y"]))

    def test_reconstruccion_con_alfabeto_y_fronteras(self):
        for n in (1,2,3,4,7,8,9,15,16,17):
            m=p.medir([0]*n+[1])
            self.assertEqual(m["bits"],(n-1).bit_length())
            self.assertEqual(m["abstenciones_minimas"],n if n>1 else 0)
            self.assertEqual(m["errores_minimos"],n-1)
        grupo=self.informe["testigo_mayor"]
        self.assertEqual(grupo["filas"],16)
        self.assertEqual(grupo["perfiles"],["26.2","74.3"])

if __name__=="__main__":
    unittest.main()
