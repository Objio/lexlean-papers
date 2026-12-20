"""Contraste opcional del PDF público íntegro en tres tamaños de Chrome.

No sube el archivo. Sin URL externa por defecto. Solo escribe la exportación
cuando se pide expresamente y la identidad del PDF coincide.
"""
import argparse
from contextlib import ExitStack
import functools
import hashlib
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import sys
import threading
from playwright.sync_api import sync_playwright

RAIZ = Path(__file__).resolve().parents[1]
PLAN = json.loads((RAIZ/"plan/disposiciones-v1.json").read_bytes())


class Servidor(SimpleHTTPRequestHandler):
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map, ".mjs":"text/javascript"}

    def log_message(self, *args):
        pass


def comprobar(browser, url, ruta, ancho, alto, captura):
    page = browser.new_page(viewport={"width":ancho,"height":alto},accept_downloads=True,
                            reduced_motion="reduce", service_workers="block")
    page.set_default_timeout(18000)
    errores, desviaciones = [], []
    def aislar(route):
        req=route.request
        if req.url.startswith((url,"blob:","data:")) and req.method in ("GET","HEAD"):
            return route.continue_()
        desviaciones.append(req.method)
        route.abort()
    page.route("**/*", aislar)
    page.on("pageerror",lambda e:errores.append(type(e).__name__))
    def exportar(boton):
        with page.expect_download() as evento:
            page.locator(boton).click()
        return json.loads(Path(evento.value.path()).read_bytes())
    def observar(fase):
        assert page.evaluate("document.documentElement.scrollWidth-innerWidth")<=1, (ancho,fase)
        if captura:
            page.screenshot(path=captura/f"documento-{fase}-{ancho}.png")
    respuesta=page.goto(url+'#pdf',wait_until='load',timeout=75000)
    assert respuesta and respuesta.ok
    page.wait_for_function("typeof document.getElementById('archivo')?.onchange==='function'")
    page.locator("#archivo").set_input_files(ruta)
    try:
        page.wait_for_selector("#resultado:not([hidden]), #aviso:not([hidden])",timeout=90000)
    except Exception:
        print(ancho,errores,desviaciones,page.locator("#mensaje-progreso").text_content()[:100])
        raise
    assert page.locator("#resultado").is_visible(),page.locator("#aviso").text_content()
    registro=exportar("#descargar")
    unidades=registro.get("disposiciones",[])
    assert len(unidades)==11,("faltan disposiciones",len(unidades))
    assert len(registro["segmentos"])==613 and len(registro["sin_clasificar"])==103
    assert page.locator("#ver-disposiciones").is_visible(),"Falta acceso al índice adicional"
    page.locator("#ver-disposiciones").focus()
    page.keyboard.press("Enter")
    assert page.locator("#cuenta").text_content()=="11"
    assert page.locator("#lista button").count()==11
    assert page.locator("#lista button[aria-pressed=true]").get_attribute("data-id")=="DT01"
    for i,criterio in enumerate(PLAN["unidades"]):
        ident=criterio["id"]
        assert unidades[i]["id"]==ident
        page.locator(f'#lista [data-id="{ident}"]').click()
        page.wait_for_selector(f'#folio[data-pagina="{criterio["pagina"]}"]',timeout=45000)
        assert ident in page.locator("#ref").text_content()
        assert page.locator("#ref").text_content().startswith(("Transitoria","Disposición final"))
        assert "Artículo" not in page.locator("#ref").text_content()
        assert 'Folio '+str(criterio["folio"]) in page.locator("#pagina").text_content()
        assert 'Sin regla' in page.locator("#estado").text_content()
        assert json.loads(page.locator("#json").text_content())==unidades[i]
        assert 'líneas' in page.locator("#atributos").text_content()
        assert page.locator("#extracto").text_content()==unidades[i]["fragment"]["texto"]
        if ident=="DT10":
            assert unidades[i]["propuesta"]["modalidad"]=="prohibición"
        if ident in ("DT01","DT05","DT06","DT07"):
            assert unidades[i]["propuesta"]["excepciones"],ident
        if ident in ("DT03","DT04","DT09"):
            assert unidades[i]["propuesta"]["condiciones"],ident
        if ident in ("DT08","DF"):
            assert unidades[i]["marcas_temporales"],ident
        esperado={"DT01":("81",28),"DT02":("128.2",40),"DT05":("209",61),
                  "DT06":("272",74),"DT07":("274",75)}
        assert page.locator("#enlaces-disposicion button").count()==int(ident in esperado)
        if ident in esperado:
            loc,destino=esperado[ident]
            page.locator("#enlaces-disposicion button").click()
            page.wait_for_selector(f'#folio[data-pagina="{destino}"]')
            assert page.locator("#ref").text_content()=="Artículo "+loc
            if ident=="DT02":
                literal=page.locator("#extracto mark").text_content()
                assert len(literal)==508
                assert hashlib.sha256(literal.encode()).hexdigest()=="0ad9f258f49bddc6dc0bf02424b67a5c748c7cf938a90383bafe18b9854c5ec7"
                assert "literal d)" in page.locator("#volver-disposicion").text_content()
                page.locator("#regla").evaluate("n=>n.scrollIntoView({block:'start'})")
                observar("literal")
                assert not page.locator("#volver-ancla").is_visible(),"El pasaje apunta a otra página"
                assert "Remisión cotejada" in page.locator("#estado").text_content()
                marca_inicial=page.locator("#extracto mark").text_content()
                page.locator("#atras").click()
                page.wait_for_selector("#folio[data-pagina='39']")
                page.locator("#volver-ancla").click()
                page.wait_for_selector("#folio[data-pagina='40']")
                assert page.locator("#extracto mark").text_content()==marca_inicial
                assert "completo" in page.locator("#trasladar").text_content()
            page.locator("#volver-disposicion").click()
            page.wait_for_selector(f'#folio[data-pagina="{criterio["pagina"]}"]')
            assert ident in page.locator("#ref").text_content()
            assert page.locator("#cuenta").text_content()=="11"
        if ident in ("DT01","DF"):
            fragmento=exportar("#descargar-uno")
            assert fragmento=={"fragment":unidades[i]["fragment"],"facts":{}}
            page.locator("#regla").evaluate("n=>n.scrollIntoView({block:'start'})")
            observar(ident)
    page.locator("#filtro").fill("desconocida-sin-resultado")
    assert page.locator("#cuenta").text_content()=="0"
    page.locator("#ver-disposiciones").click()
    assert page.locator("#cuenta").text_content()=="624"
    for consulta,ident in [("DT09","DT09"),("transitoria séptima","DT07"),("final","DF")]:
        page.locator("#filtro").fill(consulta)
        page.locator(f'#lista [data-id="{ident}"]').click()
        assert ident in page.locator("#ref").text_content()
    page.locator("#filtro").fill("69.10")
    page.locator("#lista button").first.click()
    assert page.locator("#ref").text_content()=="Artículo 69.10"
    page.wait_for_selector("#folio[data-pagina='24']")
    page.locator("#lista").evaluate("n=>n.parentNode.scrollIntoView({block:'start'})")
    observar("articulo")
    page.locator("#limpiar").click()
    page.locator("#ejemplo").click()
    page.wait_for_selector("#resultado:not([hidden])",timeout=45000)
    assert not page.locator("#ver-disposiciones").is_visible()
    otro=exportar("#descargar")
    assert "disposiciones" not in otro and "desglose" not in otro
    assert not errores and not desviaciones,(errores,desviaciones)
    page.close()
    print(ancho,"11 unidades, búsqueda, dos descargas, regreso al artículo y limpieza correctos.",flush=True)
    return registro


def main():
    if not __debug__:
        raise RuntimeError("Ejecutar sin -O")
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("pdf",type=Path)
    p.add_argument("--salida",type=Path)
    p.add_argument("--capturas",type=Path)
    p.add_argument("--publicado",action="store_true")
    a=p.parse_args()
    if hashlib.sha256(a.pdf.read_bytes()).hexdigest()!=PLAN["documento"]:
        raise SystemExit("Se requiere la edición pública de control.")
    if a.salida and a.salida.exists():
        raise SystemExit("Elija una ruta de salida nueva.")
    if a.capturas:
        a.capturas.mkdir(exist_ok=True)
    with ExitStack() as recursos:
        url='https://objio.github.io/lexlean-papers/'
        if not a.publicado:
            srv=ThreadingHTTPServer(("127.0.0.1",0),functools.partial(Servidor,directory=str(RAIZ/"docs")))
            threading.Thread(target=srv.serve_forever,daemon=True).start()
            recursos.callback(srv.server_close)
            recursos.callback(srv.shutdown)
            url=f"http://127.0.0.1:{srv.server_port}/"
        browser=recursos.enter_context(sync_playwright()).chromium.launch(headless=True,channel="chrome")
        recursos.callback(browser.close)
        original=None
        for ancho,alto in [(1366,900),(390,844),(320,740)]:
            datos=comprobar(browser,url,a.pdf.resolve(),ancho,alto,a.capturas)
            if __package__:
                from .constitucion import revisar
            else:
                from constitucion import revisar
            revisar(a.pdf,datos)
            if original is not None:
                assert original==datos,"Exportaciones divergentes"
            original=datos
        if a.salida:
            with a.salida.open("x",encoding="utf8",newline="\n") as f:
                json.dump(original,f,ensure_ascii=False,indent=2)
                f.write("\n")
    return 0


if __name__=="__main__":
    sys.exit(main())
