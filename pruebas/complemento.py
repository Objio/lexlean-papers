"""Comprueba el complemento de la edición fijada sin divulgar los textos leídos."""
from hashlib import sha256
import json
from pathlib import Path
import unicodedata
import unittest

BASE = Path(__file__).resolve().parents[1]
SELLO_PLAN = "056561e3b01d10cb7c4a156284ee8c2300673eda21044b822f9d4363b82944cf"
SELLO_COTEJO = "0853b42cbfe288c97911f7dcf912478adc5c969b534ea5a21c3d793e26c60f9c"
SELLO_COMPLEMENTO = "8df26025c958d36a43fa1d7544cf6dc1222623067d5b70f26a0350606d592cb9"
REMITEN = {"DT01":"81", "DT02":"128.2", "DT05":"209", "DT06":"272", "DT07":"274"}


def huella(texto):
    return sha256(texto.encode("utf8")).hexdigest()


def sello(objeto):
    return huella(json.dumps(objeto, ensure_ascii=False, sort_keys=True, separators=(",",":")))


def normal(texto):
    return " ".join(unicodedata.normalize("NFC", texto).split())


def referencia():
    if not __debug__:
        raise RuntimeError("El control exige Python sin -O")
    raw=(BASE/"plan/disposiciones-v1.json").read_bytes()
    contra=(BASE/"evidencia/disposiciones.json").read_bytes()
    assert sha256(raw).hexdigest()==SELLO_PLAN
    assert sha256(contra).hexdigest()==SELLO_COTEJO
    plan=json.loads(raw)
    cotejo=json.loads(contra)
    assert plan["documento"]==cotejo["pdf_sha256"] and cotejo["control_mutacion"]=="detectada"
    esperados=plan["unidades"]
    assert [x["id"] for x in esperados]==[f"DT{i:02}" for i in range(1,11)]+["DF"]
    for z,h in zip(esperados,cotejo["disposiciones"],strict=True):
        assert (z["id"],z["pagina"],z["folio"],z["caracteres"],z["sha256"])==(
            h["id"],h["pagina_fisica"],h["folio_impreso"],h["longitud_caracteres"],h["sha256"])
    return plan


def revisar_complemento(doc):
    plan=referencia()
    assert doc["sha256"]==plan["documento"]
    assert "disposiciones" in doc and "desglose" in doc
    unidades=doc["disposiciones"]
    assert type(unidades) is list and len(unidades)==11
    assert doc["desglose"]=={"schema":plan["protocolo"],"lineas":{
        "preambulo":12,"rubricas":214,"transitorias":31,"final":2,"cierre":453}}
    hojas={}
    for t in doc["sin_clasificar"]:
        lineas=t["texto"].splitlines()
        assert len(lineas)==t["hasta"]-t["desde"]+1
        for i,linea in enumerate(lineas,t["desde"]):
            k=t["pagina"],i
            assert k not in hojas
            hojas[k]=linea
    assert len(hojas)==sum(doc["desglose"]["lineas"].values())==plan["antes"]["lineas"]
    cubiertas=set()
    destinos={z["fragment"]["localizador"]:z for z in doc["segmentos"]}
    for u,e in zip(unidades,plan["unidades"],strict=True):
        num=e["id"]
        assert u["id"]==num and u["pagina"]==e["pagina"]==u["fin"]
        assert u["ubicacion"]=={"desde":e["desde"],"hasta":e["hasta"],"folio":e["folio"],
                                "pasaje_sha256":e["sha256"]}
        assert doc["folios_impresos"][e["pagina"]-1]==e["folio"]
        claves=[(e["pagina"],j) for j in range(e["desde"],e["hasta"]+1)]
        assert not cubiertas.intersection(claves)
        cubiertas.update(claves)
        texto=normal(" ".join(hojas[k] for k in claves))
        assert len(texto)==e["caracteres"] and huella(texto)==e["sha256"]
        assert u["fragment"]=={"norma":"CONSTITUCION-2024","localizador":num,"texto":texto}
        r=u["recibo"]
        assert r["schema"]=="rd.review-ir/1" and r["input_sha256"]==sello(u["fragment"])
        assert r["status"]=="abstain" and r["reason"]=="unmapped"
        assert r["admitted"] is False and r["binding"] is False and r["proof_ref"] is None
        assert r["program"]==[] and r["rule"] is None and r["revision_id"] is None
        assert r["compile_run_id"]==sello({k:v for k,v in r.items() if k!="compile_run_id"})
        b=u["borrador"]
        assert b["signo"] is None and b["prueba"] is None and b["aplicable"] is False
        assert b["vigencia"]=="desconocida" and b["fuente"]=={
            "sha256":doc["sha256"],"localizador":num,"inicio":e["pagina"],"fin":e["pagina"]}
        assert len(u["enlaces"])==int(num in REMITEN)
        if num in REMITEN:
            ref=REMITEN[num]
            enlace=u["enlaces"][0]
            assert enlace["localizador"]==ref and enlace["activa"] is False
            assert enlace["tipo"]=="remision_textual" and enlace["articulo"]==ref.split(".")[0]
            destino=destinos[ref]
            t=destino["fragment"]["texto"]
            assert huella(normal(t))==enlace["destino_sha256"]
            if num=="DT02":
                assert (enlace["numeral"],enlace["literal"],enlace["pagina"],enlace["fin"])==("2","d",40,40)
                i=enlace["intervalo"]
                assert i["unidad"]=="UTF-16" and i["fin_exclusivo"] is True
                literal=t.encode("utf-16-le")[2*i["inicio"]:2*i["fin"]].decode("utf-16-le")
                assert literal.startswith("d) ") and len(literal)==508
                assert huella(literal)==i["sha256"]=="0ad9f258f49bddc6dc0bf02424b67a5c748c7cf938a90383bafe18b9854c5ec7"
            else:
                assert enlace["numeral"] is None and enlace["literal"] is None
                assert (enlace["pagina"],enlace["fin"])==(destino["pagina"],destino["fin"])
    assert len(cubiertas)==33 and unidades[9]["propuesta"]["modalidad"]=="prohibición"
    assert all(unidades[i]["propuesta"]["excepciones"] for i in (0,4,5,6))
    assert all(unidades[i]["propuesta"]["condiciones"] for i in (2,3,8))
    assert all(unidades[i]["marcas_temporales"] for i in (7,10))
    assert sello({k:doc[k] for k in ("desglose","disposiciones")})==SELLO_COMPLEMENTO
    return {"identificadores":[x["id"] for x in unidades], "lineas":len(cubiertas),
            "enlaces_documentales":len(REMITEN), "sha256":SELLO_COMPLEMENTO,
            "reglas_admitidas":sum(x["recibo"]["admitted"] for x in unidades)}


class ControlSinPDF(unittest.TestCase):
    def test_dos_extractores_del_mismo_documento(self):
        plan=referencia()
        self.assertEqual(len({x["sha256"] for x in plan["unidades"]}),11)
        self.assertEqual(sum(x["caracteres"] for x in plan["unidades"]),2528)

    def test_lineas_de_control_sin_solapamiento(self):
        xs=referencia()["unidades"]
        posiciones=[(x["pagina"],k) for x in xs for k in range(x["desde"],x["hasta"]+1)]
        self.assertEqual(len(posiciones),33)
        self.assertEqual(len(set(posiciones)),33)
        self.assertNotIn((77,11),posiciones)
        self.assertNotIn((77,14),posiciones)

    def test_ausencia_del_complemento_detiene_la_validacion(self):
        with self.assertRaises(AssertionError):
            revisar_complemento({"sha256":referencia()["documento"]})
