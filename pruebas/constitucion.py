"""Validación de la exportación del lector contra el PDF público de control."""
from pathlib import Path
import hashlib
import json
import re
import sys
import unicodedata
from collections import Counter

if __package__:
    from .complemento import revisar_complemento
else:
    from complemento import revisar_complemento

SHA = "0f4da013601cbb9dda0cd6ec7695611180ec0d1af51550041ed67875f56dcaa3"
REFERENCIA = {"26.2":8, "69.6":23, "69.10":24, "74.3":25, "112":35, "113":35,
              "138.2":43, "185.2":56, "188":57}


# Huella del índice de la primera edición del laboratorio. Incluye cada programa
# con su localizador y el texto que realmente salió del lector.
INDICE = "2db0c284d3b6d813e44cf17cfbb85ca97f01c439852ed1350305846602600fc5"
TRAMOS = "fe2c09620b08b619162c81578c5020e8dccc6d35791ee10f7b3d7e3028fc5f8e"


def huella_json(x):
    serie=json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(",",":"))
    return hashlib.sha256(serie.encode("utf8")).hexdigest()


def revisar(pdf, salida):
    if not __debug__:
        raise RuntimeError("Ejecutar sin -O")
    assert hashlib.sha256(pdf.read_bytes()).hexdigest() == SHA, "Edición distinta de la utilizada en este control"
    assert salida["sha256"] == SHA and salida["schema"]=="lexleanrd.documento/1"
    assert salida["paginas"] == 96 and not salida["sin_texto"]
    assert salida["folios_impresos"] == list(range(3,99))
    assert salida["identificacion"]=={"clase":"edicion_conocida","completa":True,"paginaReferencia":None}
    assert salida["identificacion"]["completa"] is True
    assert salida["binding"] is False and salida["admitted"] is False and salida["proof_ref"] is None
    tramos=salida["sin_clasificar"]
    assert huella_json(tramos)==TRAMOS
    assert len(tramos)==103 and len({t["pagina"] for t in tramos})==77
    assert all(set(t)=={"pagina","desde","hasta","texto"} and 1<=t["desde"]<=t["hasta"] for t in tramos)
    segmentos=salida["segmentos"]
    assert len(segmentos)==613 and len({s["id"] for s in segmentos})==len(segmentos)
    refs=Counter(s["fragment"]["localizador"] for s in segmentos)
    assert all(n==1 for n in refs.values())
    assert {int(r) for r in refs if r.isdecimal()} == set(range(1,279))
    indice=[{k:s[k] for k in ("id","fragment","pagina","fin","recibo")} for s in segmentos]
    assert huella_json(indice)==INDICE
    motivos=Counter()
    tipados={}
    for s in segmentos:
        recibo=s["recibo"]
        f=s["fragment"]
        loc=f["localizador"]
        assert f["norma"]=="CONSTITUCION-2024"
        assert 1<=s["pagina"]<=s["fin"]<=96 and not s["avisos"]
        assert s["borrador"]["aplicable"] is False
        assert s["borrador"]["fuente"]=={"sha256":SHA,"inicio":s["pagina"],"fin":s["fin"],"localizador":loc}
        assert recibo["proof_ref"] is None and recibo["binding"] is False and recibo["admitted"] is False
        assert recibo["schema"]=="rd.review-ir/1"
        huella=hashlib.sha256(json.dumps(f,sort_keys=True,ensure_ascii=False,separators=(",",":")).encode("utf8")).hexdigest()
        assert recibo["input_sha256"]==huella
        if recibo["status"]=="candidate":
            pasaje=re.sub(r"\s+"," ",unicodedata.normalize("NFC",f["texto"]).strip())
            assert recibo["locator"]["article"]==loc and recibo["locator"]["page"]==s["pagina"]
            assert recibo["locator"]["passage_sha256"]==hashlib.sha256(pasaje.encode("utf8")).hexdigest()
            assert recibo["rule"]["temporal_status"]=="unknown" and recibo["rule"]["review_state"]=="proposed"
            operador=recibo["rule"]["operator"]
            signo={"duty":"obliga","ban":"prohibe"}.get(operador)
            assert s["borrador"]["signo"]==signo
            assert bool(s["borrador"]["notaModalidad"])==(signo is None)
            tipados[loc]=s["pagina"]
        else:
            assert recibo["status"]=="abstain" and recibo["rule"] is None and recibo["program"]==[]
            motivos[recibo["reason"]]+=1
    assert tipados==REFERENCIA
    assert motivos=={"quarantine":1,"untyped_anchor":25,"unmapped":578}
    complemento=revisar_complemento(salida)
    return {"complemento":complemento,"pdf_sha256":SHA,"paginas":96,"folios":[3,98],"identificadores_de_articulo":278,
            "tramos_sin_clasificar":len(tramos),"paginas_con_tramos_sin_clasificar":77,
            "indice_sha256":INDICE,"tramos_sha256":TRAMOS,
            "segmentos_superpuestos":len(segmentos),"candidatos_por_pagina":tipados,"abstenciones":dict(motivos),
            "alcance":"Exportación específica. Los números, huellas y páginas no validan el significado ni la vigencia."}


if __name__=="__main__":
    if len(sys.argv)!=3:
        raise SystemExit("Indique la ruta del PDF publicado y la del JSON descargado")
    informe=revisar(Path(sys.argv[1]),json.loads(Path(sys.argv[2]).read_text(encoding="utf8")))
    print(json.dumps(informe,ensure_ascii=False,indent=2))
