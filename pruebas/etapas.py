"""El verificador también tiene que demostrar que sabe detenerse."""
import copy
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
import verificar as v


class Controles(unittest.TestCase):
    def setUp(self):
        self.plan = v.plan_esperado()
        self.ids = [s["id"] for s in self.plan["etapas"]]

    def test_lean_por_nombre_y_ruta(self):
        nombre = Path(sys.executable).name
        encontrado = v.shutil.which(nombre)
        if encontrado:
            self.assertEqual(Path(v.ejecutable(nombre)).absolute(), Path(encontrado).absolute())
        self.assertEqual(Path(v.ejecutable(sys.executable)), Path(sys.executable))
        self.assertEqual(v.ejecutable('sin-ejecutable-lexlean-0901'), 'sin-ejecutable-lexlean-0901')

    def test_censo_lean_cotejado_con_la_tabla(self):
        nombres = ["formal/CanonicoBase.lean", "formal/CanonicoFibra.lean", "formal/Canonico.lean",
                   "pruebas/canonico.py", "evidencia/filas_procedencia.csv"]
        self.assertTrue(set(nombres) <= set(v.entradas("B8")))
        self.assertTrue(any("pruebas/canonico.py" in cmd for cmd in v.mandatos("lean")["B8"]))

    def test_reconstruccion_de_premisas_requiere_contraste_y_rechazos(self):
        archivos=set(v.entradas("B8"))
        self.assertTrue({"plan/procedencia-v1.json", "docs/revision.mjs", "docs/revision-ui.mjs",
                         "docs/revision.css","docs/censo.mjs", "docs/base-revision.txt",
                         "formal/Procedencia.lean","formal/NegativosProcedencia.lean",
                         "formal/Suplemento.lean","formal/NegativosSuplemento.lean",
                         "pruebas/generar_revision.mjs", "comprobar_revision.py", "ejemplos/revision/solicitud.json",
                         "conjeturas/procedencia.py","evidencia/procedencia.json","metodo/procedencia.md"} <= archivos)
        for prueba in ["pruebas/revision.test.mjs","pruebas/censo.test.mjs","pruebas/procedencia.py",
                       "pruebas/descarga_revision.py","pruebas/revision_navegador.py"]:
            self.assertIn(prueba,archivos)
            self.assertTrue(any(prueba in c for c in v.mandatos("lean")["B8"]))

    def test_disposiciones_y_sus_criterios_estan_en_el_recibo(self):
        self.assertTrue({"plan/disposiciones-v1.json","docs/disposiciones.mjs",
                         "pruebas/disposiciones.test.mjs","pruebas/complemento.py",
                         "pruebas/constitucion.py","pruebas/mutaciones_constitucion.py",
                         "pruebas/extraer_disposiciones.py","metodo/disposiciones.md"} <= set(v.entradas("B7")))
        self.assertTrue(any("pruebas/disposiciones.test.mjs" in c for c in v.mandatos("lean")["B7"]))

    def test_orden_cerrado_y_padres_anteriores(self):
        v.validar(self.plan)
        self.assertEqual(len(self.ids), len(set(self.ids)))
        self.assertEqual(self.ids[0], "B0")
        for i, t in enumerate(self.plan["etapas"][1:], 1):
            self.assertTrue(t["requiere"] and set(t["requiere"]) <= set(self.ids[:i]))
        self.assertGreaterEqual(len(self.ids), 7)

    def test_alteraciones_de_contrato(self):
        for clave, valor in [("id","B0"), ("requiere",[]), ("requiere",["B7"]),
                             ("requiere",["X"]),("comando","echo verde"),("criterio","ya está")]:
            with self.subTest(clave=clave, valor=valor):
                corrupto = copy.deepcopy(self.plan)
                corrupto["etapas"][1][clave] = valor
                with self.assertRaises(ValueError):
                    v.validar(corrupto)
        for k in ("etapas", "protocolo"):
            sin = copy.deepcopy(self.plan)
            del sin[k]
            with self.assertRaises(ValueError):
                v.validar(sin)

    def test_no_avanzar_tras_fallo(self):
        estados = {}
        for i in self.ids:
            if i == "B0":
                estados[i] = "rojo"
                continue
            self.assertTrue(v.impedimentos(self.plan, i, estados))
            estados[i] = "bloqueado"
        self.assertNotIn("verde", estados.values())

    def test_ninguna_omision_o_atestacion_verbal_libera(self):
        for marca in (None, "aprobado", "verde ", True, "bloqueado", "rojo"):
            for t in self.plan["etapas"][1:]:
                prev = {j: "verde" for j in t["requiere"]}
                primero = t["requiere"][0]
                self.assertFalse(v.impedimentos(self.plan, t["id"], prev))
                if marca is None:
                    del prev[primero]
                else:
                    prev[primero] = marca
                self.assertEqual(v.impedimentos(self.plan, t["id"], prev), [primero])

    def test_cambio_de_archivo_y_de_predecesor(self):
        with tempfile.TemporaryDirectory() as base:
            raiz = Path(base)
            nombres = ["norma", "prueba"]
            for n in nombres:
                (raiz / n).write_bytes(b"v1")
            inicial = v.huella(raiz, nombres, {"B1":"a"})
            self.assertEqual(inicial, v.huella(raiz, nombres[::-1], {"B1":"a"}))
            self.assertNotEqual(inicial, v.huella(raiz, nombres, {"B1":"b"}))
            (raiz / "norma").write_bytes(b"v2")
            self.assertNotEqual(inicial, v.huella(raiz, nombres, {"B1":"a"}))
            for error in ([], ["ausente"], ["../invalido"], ["norma", "norma"]):
                with self.assertRaises((OSError, ValueError)):
                    v.huella(raiz,error,{})

    def test_no_se_aprueba_con_reporte_vacio_o_falso(self):
        self.assertFalse(v.completo(self.plan, []))
        filas = [{"id":i, "estado":"verde", "sha256":None} for i in self.ids]
        self.assertFalse(v.completo(self.plan,filas))
        with self.assertRaises(ValueError):
            v.impedimentos(self.plan, "X", {})

    def test_verde_inventado_y_huella_cambiada(self):
        falsas = [{"id":i,"estado":"verde","sha256":"0"*64,"controles":1,"bloqueada_por":[]}
                  for i in self.ids]
        self.assertFalse(v.completo(self.plan,falsas))
        falsas[1]["bloqueada_por"] = ["B0"]
        self.assertFalse(v.completo(self.plan,falsas))

    def test_version_material_de_lean(self):
        self.assertEqual(v.version_lean("Lean (version 4.24.0, x86_64, Release)"), "4.24.0")
        self.assertEqual(v.version_lean("Lean (version 4.37.1, aarch64, Release)"), "4.37.1")
        for cadena in ("", "4.24.0", "Lean (version 4.24.0-rc1)", "Lean (version 4.24.02)"):
            with self.assertRaises(ValueError):
                v.version_lean(cadena)

    def test_nuevas_entradas_y_explicacion(self):
        self.assertIn("docs/tiempo.mjs",v.ARCHIVOS["B3"])
        self.assertIn("pruebas/tiempo.test.mjs",v.ARCHIVOS["B3"])
        self.assertIn("docs/casos.css",v.ARCHIVOS["B8"])
        self.assertIn("docs/recorrido.mjs",v.ARCHIVOS["B8"])
        self.assertIn("docs/recorrido.css",v.ARCHIVOS["B8"])
        for paso in self.plan["etapas"]:
            fila=v.fila_etapa(paso,[])
            self.assertTrue(set(paso).issubset(fila))
            self.assertEqual(fila["requiere"],paso["requiere"])
            self.assertEqual(fila["estado"],"bloqueado")
            self.assertIsNone(fila["sha256"])

    def test_derivacion_ligada_a_b8(self):
        self.assertTrue({"plan/derivacion-v1.json", "docs/derivacion.mjs", "docs/base-lean.txt",
                         "pruebas/derivacion.test.mjs", "pruebas/instancia.py", "pruebas/generar_caso.mjs",
                         "comprobar_caso.py", "docs/derivacion-ui.mjs", "docs/derivacion.css"} <= set(v.entradas("B8")))
        pruebas=v.mandatos("lean")["B8"]
        self.assertTrue(any("pruebas/instancia.py" in cmd for cmd in pruebas))
        self.assertTrue(any("pruebas/derivacion.test.mjs" in cmd for cmd in pruebas))
        self.assertTrue(any("pruebas/navegador.py" in cmd for cmd in pruebas))

    def test_cadena_editorial_e_identificacion(self):
        self.assertTrue({"plan/identificacion-v1.json", "formal/Identificacion.lean", "conjeturas/identificacion.py",
                          "evidencia/identificacion.json", "pruebas/identificacion.py", "pruebas/serie.py",
                          "docs/conocimiento.json", "docs/indice.mjs", "docs/indice.css", "metodo/guia.json"} <= set(v.entradas("B8")))
        for nombre in ["pruebas/identificacion.py","pruebas/serie.py"]:
            self.assertTrue(any(nombre in cmd for cmd in v.mandatos("lean")["B8"]))

    def test_voto_presidencial(self):
        bloque=set(v.entradas("B6"))
        self.assertTrue({"conjeturas/consejo.py","conjeturas/coste_consejo.py","conjeturas/test_consejo.py",
                         "conjeturas/test_coste_consejo.py","evidencia/consejo.json","evidencia/coste-consejo.json",
                         "formal/Consejo.lean","formal/CosteConsejo.lean","formal/ConteoConsejo.lean",
                         "formal/GlobalConsejo.lean","pruebas/desempate.py",
                         "plan/desempate-v1.json","docs/desempate.mjs","pruebas/desempate.test.mjs"} <= bloque)
        self.assertIn("docs/desempate.css",v.entradas("B8"))
        for nombre in ["pruebas/desempate.py","pruebas/desempate.test.mjs"]:
            self.assertTrue(any(nombre in cmd for cmd in v.mandatos("lean")["B6"]))

    def test_calibracion_editorial(self):
        archivos=set(v.entradas("B8"))
        for nombre in ["training_p5.json","validation_p5.json","curva.json","plan_calibracion_p5_v1.json",
                       "simulador.py","calibrar.py"]:
            self.assertIn("papers/serie/potencia/"+nombre,archivos)
        self.assertTrue({"pruebas/calibracion.py","pruebas/estadistica/control_p5.py","pruebas/piloto.py",
                         "evidencia/potencia/ejemplo_analitico.csv","pruebas/estadistica/agregados_p5.py"}<=archivos)
        self.assertTrue(any("pruebas/estadistica" in cmd for cmd in v.mandatos("lean")["B8"]))
        self.assertTrue(any("pruebas/calibracion.py" in cmd for cmd in v.mandatos("lean")["B8"]))

    def test_ensayo_de_tres_instancias(self):
        self.assertTrue({"pruebas/ensayo/control_ensayo.py","pruebas/ensayo/datos_sinteticos.json",
                         "pruebas/ensayo/test_ensayo.py","metodo/ensayo.md"}<=set(v.entradas("B8")))
        self.assertTrue(any("pruebas/ensayo" in cmd for cmd in v.mandatos("lean")["B8"]))

    def test_diseno_con_perdida_selectiva(self):
        raiz="papers/serie/potencia/"
        recursos={raiz+f for f in ["candidato.py","plan_candidato.json","resultado_candidato.json",
                                   "contraste_candidato.py","cotejo_analitico.py","presupuesto.py"]}
        self.assertTrue(recursos|{"test_serie_candidato_resultado.py","metodo/seleccion.md"}<=set(v.entradas("B8")))
        self.assertTrue(any("test_serie_candidato_resultado" in cmd for cmd in v.mandatos("lean")["B8"]))

    def test_validacion_del_json_duplicado(self):
        with self.assertRaises(ValueError):
            v.sin_duplicados([("estado","rojo"), ("estado","verde")])


if __name__ == "__main__":
    unittest.main()
