"""Recorrido autónomo. Sirve solo docs sobre loopback y bloquea tráfico ajeno."""
import contextlib
import functools
import json
import os
import tempfile
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright

if not __debug__:
    raise SystemExit("Ejecutar sin optimización")
www=Path(__file__).resolve().parents[1]/"docs"


class Servidor(SimpleHTTPRequestHandler):
    extensions_map={**SimpleHTTPRequestHandler.extensions_map,".mjs":"text/javascript"}
    def log_message(self, *args):
        pass


def descargar(page, boton):
    with page.expect_download() as archivo:
        page.locator(boton).click()
    return json.loads(Path(archivo.value.path()).read_text(encoding="utf8"))


def revisar(page,w,estado):
    page.wait_for_timeout(100)
    desborde=page.evaluate("document.documentElement.scrollWidth-innerWidth")
    assert desborde<=1,(estado,w,desborde)


def recorrido(page,base,w):
    errores, red=[],[]
    def soloLocal(ruta):
        pet=ruta.request
        if pet.method=="GET" and (pet.url.startswith(base) or pet.url.startswith(("data:","blob:"))):
            return ruta.continue_()
        red.append(pet.method)
        return ruta.abort()
    page.on("dialog",lambda dialog:dialog.accept())
    page.on("pageerror",lambda e:errores.append(str(e)[:180]))
    page.route("**/*",soloLocal)
    page.set_default_timeout(12000)
    res=page.goto(base+"#casos",wait_until="load",timeout=40000)
    assert res and res.ok
    assert page.locator("#casos").is_visible(), "El enlace debe abrir la vista elegida"
    page.locator("#abrir-pdf").click()
    assert page.url.endswith("#pdf")
    assert page.locator("h1:visible").count()==1
    assert page.locator("#mini-hemiciclo > *").count()==32, errores
    revisar(page,w,"portada")
    page.locator("#ejemplo").click()
    page.wait_for_selector("#resultado:not([hidden])",timeout=40000)
    page.locator("#filtro").fill("69.10")
    page.locator("#lista button").first.click()
    page.wait_for_selector("#folio[data-pagina='1']")
    datos=descargar(page,"#descargar")
    assert datos["identificacion"]["clase"]=="extracto" and datos["paginas"]==1
    assert not datos["binding"] and datos["proof_ref"] is None
    items=datos["segmentos"]
    assert len(items)==2
    assert isinstance(datos["sin_clasificar"],list)
    assert page.locator("#sin-clasificar").is_visible()==bool(datos["sin_clasificar"])
    sub=next(s for s in items if s["fragment"]["localizador"]=="69.10")
    assert sub["pagina"]==1 and sub["recibo"]["locator"]["page"]==24
    assert sub["recibo"]["status"]=="candidate" and not sub["borrador"]["aplicable"]
    pieza=descargar(page,"#descargar-uno")
    assert pieza=={"fragment":sub["fragment"],"facts":{}}
    revisar(page,w,"lector")
    page.locator("#abrir-voto").click()
    page.locator("#unanimidad").click()
    assert "quórum" in page.locator("#dictamen").inner_text().lower()
    page.locator("#igualdad").click()
    assert "12" in page.locator("#dictamen").inner_text()
    assert page.locator("#grande .si").count()==12
    revisar(page,w,"votación")
    page.locator("#abrir-casos").click()
    page.locator("#caso-ejemplo").click()
    page.wait_for_selector("#expediente:not([hidden])")
    antes=descargar(page,"#descargar-caso")
    assert antes["evaluacion"]["estado"]=="parcial"
    assert len(antes["caso"]["partes"])==3 and len(antes["mapa"]["nodos"])==19
    assert antes["binding"] is False and antes["proof_ref"] is None
    assert len(antes["mapa"]["aristas"])==22
    assert all(antes["revisiones"][r["id"]]["fecha"]==r["fechaAplicacion"] for r in antes["caso"]["reglas"])
    assert page.locator("#grafo [data-nodo]").count()==19
    cruces=page.locator("#grafo").evaluate("""root=>{
        const nodos=[...root.querySelectorAll("[data-nodo]")].map(n=>[n.offsetLeft,n.offsetTop,n.offsetWidth,n.offsetHeight,n.dataset.nodo]);
        const mal=[];
        for(const [i,p] of [...root.querySelectorAll("path")].entries()){
            const largo=p.getTotalLength();
            for(let j=1;j<largo;j+=2){
                const {x,y}=p.getPointAtLength(j);
                const n=nodos.find(([a,b,w,h])=>x>a+1&&x<a+w-1&&y>b+1&&y<b+h-1);
                if(n){mal.push([i,n[4]]);break}
            }
        }
        return mal
    }""")
    assert not cruces,cruces
    assert page.locator("#grafo [data-nodo='fuente:N_SUP'] b").inner_text().startswith("S1")
    page.locator("#grafo [data-nodo='regla:N_SUP']").click()
    assert "N_SUP" in page.locator("#seleccion").inner_text()
    page.locator("#ver-minimos").click()
    assert page.locator("#alternativas li").count()==2
    assert "permite" in page.locator("#alternativas").inner_text().lower()
    assert (descargar(page,"#descargar-caso"))["caso"]==antes["caso"]
    page.locator("#preparar-lean").click()
    page.wait_for_selector("#guardar-lean")
    assert "prohibición" in page.locator("#resultado-lean").inner_text().lower()
    assert page.locator("#tabla-lean tbody tr").count()==4
    assert page.locator("#objetivos-lean [data-objetivo]").count()==4
    page.locator("#tabla-lean button[data-mascara='2']").click()
    assert "exceptuada" in page.locator("#pasos-lean").inner_text().lower()
    assert "permiso" in page.locator("#pasos-lean").inner_text().lower()
    page.locator("#tabla-lean button[data-mascara='1']").click()
    assert "sin efecto" in page.locator("#pasos-lean").inner_text().lower()
    page.locator("#tabla-lean button[data-mascara='0']").click()
    assert "desplazada" in page.locator("#pasos-lean").inner_text().lower()
    assert page.locator("#tabla-lean button[aria-pressed=true]").count()==1
    solicitud=descargar(page,"#guardar-solicitud")
    assert solicitud["caso"]==antes["caso"] and solicitud["revisiones"]==antes["revisiones"]
    assert solicitud["vinculo"]["inversa"]=="afirmada" and solicitud["oposicionConfirmada"] is True
    with page.expect_download() as archivo:
        page.locator("#guardar-lean").click()
    codigo=Path(archivo.value.path()).read_text(encoding="utf8")
    assert "theorem fronteraExacta" in codigo and "H_AVISO" not in codigo
    assert codigo.startswith((www/"base-lean.txt").read_text(encoding="utf8"))
    assert page.locator("#huella-lean").inner_text() in codigo
    revisar(page,w,"expediente con derivación")
    page.locator("#clave-lean").evaluate("e=>e.open=true")
    page.locator("#oposicion-lean").uncheck()
    assert not page.locator("#guardar-lean").count()
    page.locator("#preparar-lean").click()
    page.wait_for_selector("#rechazo-lean")
    assert not page.locator("#guardar-solicitud").count()
    page.locator("#oposicion-lean").check()
    page.locator("#preparar-lean").click()
    page.wait_for_selector("#guardar-lean")
    assert (descargar(page,"#descargar-caso"))["caso"]==antes["caso"]
    revisar(page,w,"expediente")
    page.locator("#aplicar-entrega").click()
    assert not page.locator("#guardar-lean").count()
    despues=descargar(page,"#descargar-caso")
    assert any(x["regla"]=="N_ENTREGA" for x in despues["evaluacion"]["consecuencias"])
    assert not page.locator("#alternativas li").count()
    page.locator("#abrir-pdf").click()
    page.locator("#archivo").set_input_files({"name":"no.pdf","mimeType":"application/pdf","buffer":b"no es un PDF"})
    page.wait_for_selector("#aviso:not([hidden])")
    assert not page.locator("#resultado").is_visible()
    assert "PDF" in page.locator("#aviso").inner_text()
    page.locator("#abrir-casos").click()
    page.locator("#registro").set_input_files({"name":"p.json","mimeType":"application/json","buffer":b'{"caso":{}}'})
    page.wait_for_selector("#error-caso:not([hidden])")
    assert descargar(page,"#descargar-caso")["caso"]==despues["caso"]
    for fecha in ("fecha-invalida","2025-02-29"):
        alterado=json.loads(json.dumps(antes))
        alterado["revisiones"]["N_SUP"]["fecha"]=fecha
        page.locator("#registro").set_input_files({"name":"invalido.json","mimeType":"application/json",
            "buffer":json.dumps(alterado).encode("utf8")})
        page.wait_for_function("() => document.querySelector('#error-caso').textContent.toLowerCase().includes('fecha')")
        assert descargar(page,"#descargar-caso")["caso"]==despues["caso"]
    page.locator("#registro").set_input_files({"name":"recuperado.json","mimeType":"application/json",
        "buffer":json.dumps(antes).encode("utf8")})
    page.locator("#tab-reglas[aria-pressed=true]").wait_for()
    revisable=descargar(page,"#descargar-caso")
    assert not revisable["evaluacion"]["consecuencias"] and not any(t["revisada"] for t in revisable["caso"]["reglas"])
    assert page.locator("[data-regla=N_SUP] input[type=date]").input_value()==antes["revisiones"]["N_SUP"]["fecha"]
    page.locator("#abrir-recorrido").click()
    page.wait_for_selector("#resultados-serie [data-seccion]")
    assert page.locator("#resultados-serie [data-seccion]").count()==31
    assert page.locator("#biblioteca video").count()==0
    assert page.locator("#biblioteca a[href*='.pdf']").count()>=5
    assert page.locator("#biblioteca a[href*='conocimiento.json']").count()==1
    assert "desplazada" in page.locator("#modelos-identicos [data-fila='0']").inner_text().lower()
    assert "inactiv" in page.locator("#modelos-identicos [data-fila='0']").inner_text().lower()
    page.locator("#indice-articulo").select_option("P4")
    assert page.locator("#resultados-serie [data-seccion]").count()==6
    page.locator("#indice-buscar").fill("identificacion")
    assert page.locator("#resultados-serie [data-seccion='P4.5']").count()==1
    page.locator("#resultados-serie [data-seccion='P4.5'] summary").click()
    assert "6.561" in page.locator("[data-seccion='P4.5']").inner_text()
    assert page.locator("[data-seccion='P4.5'] a[href*='identificacion.json']").count()==1
    page.locator("#indice-buscar").fill("noexistezz999")
    assert page.locator("#resultados-serie [data-seccion]").count()==0
    assert "Sin coincidencias" in page.locator("#cuenta-serie").inner_text()
    page.locator("#indice-reset").click()
    assert page.locator("#resultados-serie [data-seccion]").count()==31
    page.locator("#indice-estado").select_option("protocolo")
    assert page.locator("#resultados-serie [data-seccion='P5.3']").count()==1
    page.locator("#indice-reset").click()
    assert page.locator("#modelos-identicos tr[data-fila]").count()==4
    assert page.locator("#modelos-identicos tr[data-distinto=true]").count()==0
    page.locator("#cambiar-preferencia").click()
    assert page.locator("#modelos-identicos tr[data-distinto=true]").count()==1
    assert "conflicto" in page.locator("#modelos-identicos tr[data-distinto=true]").inner_text().lower()
    page.locator("#cambiar-preferencia").click()
    assert page.locator("#modelos-identicos tr[data-distinto=true]").count()==0
    page.locator("#indice-buscar").fill("quórum")
    assert 0<page.locator("#resultados-serie [data-seccion]").count()<31
    page.locator("#indice-reset").click()
    page.locator("[data-seccion='P3.5'] summary").click()
    page.locator("[data-seccion='P3.5'] [data-ir='P4.5']").click()
    assert page.locator("details[data-seccion='P4.5'][open]").count()==1
    assert page.url.endswith("#P4.5")
    page.locator("#indice-reset").click()
    revisar(page,w,"índice de la serie")
    assert page.locator("#demostracion-coherencia").is_visible()
    page.locator("#soporte-v").check()
    page.locator("#soporte-f").check()
    assert "conflicto" in page.locator("#estado-logico").inner_text().lower()
    page.locator("#soporte-v").uncheck()
    page.locator("#soporte-f").uncheck()
    assert "sin dato" in page.locator("#estado-logico").inner_text().lower()
    page.locator("#otra-lectura").check()
    page.locator('#salida-tiempo h3',has_text='tensión').wait_for()
    page.locator('#fecha-hecho').fill('2025-06-30')
    page.locator('#salida-tiempo h3',has_text='Aplicación').wait_for()
    page.locator('#fecha-ausente').check()
    page.locator('#salida-tiempo [data-estado="applicability_unknown"]').wait_for()
    page.locator('#local-ver').click()
    assert 'superados' in page.locator('#resultado-local').inner_text()
    revisar(page,w,"control")
    if w==1366:
        page.locator("#abrir-casos").click()
        page.locator("#nuevo-caso").click()
        page.locator("#agregar-parte").click()
        page.locator("#agregar-hecho").click()
        page.locator("#tab-pruebas").click()
        page.locator("#pruebas-pdf").set_input_files(str(www/"ejemplo.pdf"))
        page.locator("[data-prueba]").wait_for()
        assert page.locator("[data-prueba]").count()==1
        real=descargar(page,"#descargar-caso")
        doc=real["caso"]["pruebas"][0]
        assert doc["sha256"]==datos["sha256"] and doc["admision"]=="pendiente"
        assert len(real["caso"]["partes"])>=2 and not real["evaluacion"]["consecuencias"]
        assert "base64" not in json.dumps(real)
        page.locator("#abrir-pdf").click()
        page.locator("#ejemplo").click()
        page.locator("#resultado:not([hidden])").wait_for()
        page.locator("#trasladar").click()
        page.locator("[data-regla]").wait_for()
        p=descargar(page,"#descargar-caso")
        assert p["caso"]["reglas"][0]["revisada"] is False
        assert p["revisiones"]["R1"]["origen"]["sha256"]==datos["sha256"]
        assert not p["evaluacion"]["consecuencias"]
        page.locator("#abrir-pdf").click()
        page.locator("#trasladar").click()
        assert page.locator("[data-regla]").count()==1
        revisar(page,w,"regla")
        page.locator("#tab-pruebas").click()
        page.locator("[data-prueba] input[type=number]").fill("2")
        assert descargar(page,"#descargar-caso")["caso"]["pruebas"][0]["pagina"] is None
    page.goto(base+"#desempate",wait_until="load")
    page.locator("#coste-puntos tr[data-punto]").first.wait_for()
    assert page.locator("#voto").is_visible()
    assert page.locator("#votos-consejo [data-voto]").count()==8
    assert page.locator("#coste-puntos tr[data-punto]").count()==6
    assert "280" in page.locator("#coste-resumen").inner_text() and "560" in page.locator("#coste-resumen").inner_text()
    assert "abstenerse" in page.locator("#fallo-consejo").inner_text().lower()
    totales=page.locator("#totales-consejo").inner_text()
    page.locator("#mostrar-presidencia").check()
    assert page.locator("#coste-puntos tr[data-punto]").count()==1
    assert "admitir" in page.locator("#fallo-consejo").inner_text().lower()
    page.locator("#intercambiar-voto").click()
    assert "rechazar" in page.locator("#fallo-consejo").inner_text().lower()
    assert totales==page.locator("#totales-consejo").inner_text()
    page.locator("#intercambiar-voto").click()
    page.locator("#regla-consejo").select_option("restringido")
    assert "rechazar" in page.locator("#fallo-consejo").inner_text().lower()
    page.locator("#mostrar-presidencia").uncheck()
    assert "rechazar" in page.locator("#fallo-consejo").inner_text().lower()
    assert page.locator("#coste-puntos tr[data-punto]").count()==3
    page.locator("#empate-consejo").select_option("8")
    assert "abstenerse" in page.locator("#fallo-consejo").inner_text().lower()
    page.locator("#regla-consejo").select_option("umbral")
    assert page.locator("#coste-puntos tr[data-punto]").count()==1
    revisar(page,w,"desempate")
    page.locator("#regla-consejo").select_option("amplio")
    page.locator("#empate-consejo").select_option("6")
    page.locator("#convocatoria-consejo").select_option("1")
    assert "rechazar" in page.locator("#fallo-consejo").inner_text().lower()
    revisar(page,w,"control de quórum")
    page.goto(base+"#biblioteca",wait_until="load")
    page.locator("#modelos-identicos [data-fila='0']").wait_for()
    assert page.locator("#recorrido").is_visible()
    assert page.locator("#resultados-serie [data-seccion]").count()==31
    revisar(page,w,"enlace público de biblioteca")
    if w==1366:
        page.goto(base+"#P5.3",wait_until="load")
        page.locator("[data-seccion='P5.3'][open]").wait_for()
        def cambiar(ruta):
            cat=json.loads((www/"conocimiento.json").read_text(encoding="utf8"))
            cat["contraste"]["solicitudes"]["con_prioridad"][1]="0"*64
            ruta.fulfill(status=200,json=cat)
        page.route("**/conocimiento.json",cambiar)
        page.goto(base+"?invalido#biblioteca",wait_until="load")
        page.locator("#fallo-contraste:not([hidden])").wait_for()
        assert not page.locator("#modelos-identicos [data-fila]").count()
        assert page.locator("#resultados-serie [data-seccion]").count()==31
        assert page.locator("#cambiar-preferencia").is_disabled()
    assert not errores and not red,(errores,red)
    print(w, "lector, expediente, mapa, cambios, voto y coherencia verificados", flush=True)


with contextlib.ExitStack() as stack:
    servicio=ThreadingHTTPServer(("127.0.0.1",0),functools.partial(Servidor,directory=str(www)))
    threading.Thread(target=servicio.serve_forever,daemon=True).start()
    stack.callback(servicio.server_close)
    stack.callback(servicio.shutdown)
    base=f"http://127.0.0.1:{servicio.server_port}/"
    play=stack.enter_context(sync_playwright())
    browser=play.chromium.launch(headless=True,channel=os.getenv("LEXLEAN_CHROME","chrome") or None)
    stack.callback(browser.close)
    for ancho in (1366,390,320):
        page=browser.new_page(viewport={"width":ancho,"height":850},accept_downloads=True,reduced_motion="reduce")
        try:
            recorrido(page,base,ancho)
        finally:
            page.close()
