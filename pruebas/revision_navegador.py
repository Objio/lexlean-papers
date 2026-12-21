"""Recibos, procedencia y cambios mínimos en el navegador local o publicado."""
import argparse
from contextlib import ExitStack
import functools
import hashlib
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import os
import sys
import threading
from playwright.sync_api import sync_playwright

RAIZ = Path(__file__).resolve().parents[1]
PLAN = json.loads((RAIZ/"plan/procedencia-v1.json").read_bytes())


class Servidor(SimpleHTTPRequestHandler):
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map, ".mjs":"text/javascript"}

    def log_message(self, *args):
        pass



def comprobar(browser,url,ruta,ancho,alto,captura,destino):
    page=browser.new_page(viewport={"width":ancho,"height":alto},accept_downloads=True,
        reduced_motion="reduce",service_workers="block")
    errores,red=[],[]
    def aislar(route):
        req=route.request
        if req.method=="GET" and req.url.startswith((url,"blob:","data:")):
            return route.continue_()
        red.append(req.method)
        route.abort()
    page.route("**/*",aislar)
    page.on("pageerror",lambda e:errores.append(str(e)[:100]))
    page.set_default_timeout(14000)
    def ver(estado,clases=None):
        page.locator('#resultado-revision[data-estado="'+estado+'"]').wait_for()
        if clases is not None:
            assert page.locator("#cantidad-origenes").text_content()==str(clases)
        assert page.evaluate("document.documentElement.scrollWidth-innerWidth")<=1
        assert page.locator("#dialogo-revision").evaluate("e=>e.scrollWidth-e.clientWidth")<=1
        assert page.locator("#recibo-revision").is_enabled()
    def tomar(boton):
        with page.expect_download() as e:
            page.locator("#"+boton+"-revision").click()
        return Path(e.value.path()).read_bytes()
    def guardar(clave):
        datos=tomar("recibo")
        recibo=json.loads(datos)
        assert recibo["admitted"] is False and recibo["decision"]=="abstain"
        assert recibo["proof_ref"] is None and recibo["lean_status"]=="goal_only"
        assert set(recibo["gates"].values())=={"unknown"} and len(recibo["gates"])==6
        assert hashlib.sha256(recibo["goals"].encode()).hexdigest()==recibo["goals_sha256"]
        txt=tomar("lean")
        assert recibo["origin_id"] in txt.decode() and recibo["goals"] in txt.decode()
        assert recibo["request"]["fragment"]["texto"] not in txt.decode()
        assert txt.decode().count("\nexample : ")==5 and recibo["resguardo"] in txt.decode()
        assert recibo["revision_id"] in recibo["resguardo"]
        req=tomar("solicitud")
        assert json.loads(req)==recibo["request"]
        if destino and ancho==1366:
            for sufijo,contenido in [(".json",datos),(".lean",txt),("-solicitud.json",req)]:
                with (destino/(clave+sufijo)).open("xb") as f:
                    f.write(contenido)
        return recibo
    def imagen(n):
        if captura:
            page.locator("#dialogo-revision").evaluate("e=>{e.scrollTop=0}")
            page.screenshot(path=captura/f"prueba-{n}-{ancho}.png")
    res=page.goto(url+"#revision",wait_until='load',timeout=60000)
    assert res and res.ok
    page.locator("#dialogo-revision[open]").wait_for(timeout=46000)
    ver("open",8)
    assert "24" in page.locator("#fuente-revision").inner_text()
    assert not page.locator('#lean-revision').is_disabled()
    omitido=json.loads(tomar("recibo"))
    assert omitido["request"]["facts"]=={}
    sel=page.locator("#premisas-revision select")
    assert sel.count()==1
    sel.select_option("null")
    page.locator('#resultado-revision[data-datos="null"]').wait_for()
    nulo=json.loads(tomar("recibo"))
    assert nulo["goals"]==omitido["goals"] and nulo["review_id"]!=omitido["review_id"]
    sel.select_option("true")
    ver("supported",4)
    assert "112" in page.locator("#coincidencias").inner_text()
    imagen("extracto")
    demo=guardar("extracto")
    assert demo["request"]["documento"]["pagina"]==1 and demo["locator"]["page"]==24
    sel.select_option("false")
    ver("blocked",4)
    assert "rectificar" in page.locator("#cambios-revision").inner_text().lower()
    page.keyboard.press("Escape")
    page.wait_for_function("!document.getElementById('dialogo-revision').open")
    assert not page.locator("#premisas-revision select").count()
    assert page.locator("#recibo-revision").is_disabled()
    page.locator("#ensayar").focus()
    page.keyboard.press("Enter")
    ver("open",8)
    page.locator("#cerrar-revision").click()
    page.locator("#limpiar").click()
    assert not page.locator("#ensayar").is_visible()
    assert not page.locator("#texto-objetivos").inner_text()
    if ruta:
        page.locator("#archivo").set_input_files(ruta)
        page.wait_for_selector("#resultado:not([hidden])",timeout=100000)
        def ir(ref):
            page.locator("#filtro").fill(ref)
            page.locator("#lista button").first.click()
            if ref in PLAN["poblacion"]["perfil"]:
                page.locator("#ensayar").click()
                page.locator('#resultado-revision[data-estado="open"]').wait_for()
                assert ref in page.locator("#fuente-revision").text_content()
        ir("69.10")
        sel.select_option("true")
        ver("supported",4)
        entero=guardar("original")
        assert entero["goals"]==demo["goals"] and entero["review_id"]==demo["review_id"]
        assert entero["origin_id"]!=demo["origin_id"]
        assert entero["request"]["documento"]["pagina"]==24
        page.locator("#cerrar-revision").click()
        ir("112")
        sel.select_option("true")
        ver("supported",4)
        ley=json.loads(tomar("recibo"))
        assert ley["goals"]==entero["goals"] and ley["revision_id"]!=entero["revision_id"]
        page.locator("#cerrar-revision").click()
        ir("138.2")
        assert sel.count()==3
        sel.nth(0).select_option("true")
        sel.nth(1).select_option("true")
        sel.nth(2).select_option("true")
        ver("blocked",1)
        assert "excepción legal" in page.locator("#cambios-revision").inner_text().lower()
        imagen("excepcion")
        sel.nth(2).select_option("false")
        ver("supported",1)
        guardar("excepcion")
        sel.nth(2).select_option("null")
        ver("open",2)
        sel.nth(0).select_option("false")
        ver("blocked",2)
        page.locator("#cerrar-revision").click()
        for k in PLAN["poblacion"]["perfil"]:
            if k in ("69.10","112","138.2"):
                continue
            ir(k)
            ver("open")
            assert json.loads(tomar("recibo"))["locator"]["article"]==k
            page.locator("#cerrar-revision").click()
        ir("278")
        assert not page.locator("#ensayar").is_visible()
        page.locator("#limpiar").click()
        assert not page.locator("#dialogo-revision[open]").count()
    assert not errores and not red,(errores,red)
    page.close()
    print(ancho,"recibos, colisiones, descargas, teclado, reinicio y privacidad verificados",flush=True)


def main():
    if not __debug__:
        raise RuntimeError("Ejecutar sin -O")
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("pdf",type=Path,nargs="?")
    p.add_argument("--salida",type=Path)
    p.add_argument("--capturas",type=Path)
    p.add_argument("--publicado",action="store_true")
    a=p.parse_args()
    if a.pdf and hashlib.sha256(a.pdf.read_bytes()).hexdigest()!=PLAN["documento"]["sha256"]:
        raise SystemExit("Use el documento de referencia.")
    if a.salida:
        a.salida.mkdir()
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
        browser=recursos.enter_context(sync_playwright()).chromium.launch(headless=True,
            channel=os.getenv("LEXLEAN_CHROME","chrome") or None)
        recursos.callback(browser.close)
        for ancho,alto in [(1366,900),(390,844),(320,740)]:
            comprobar(browser,url,a.pdf.resolve() if a.pdf else None,ancho,alto,a.capturas,a.salida)
    return 0


if __name__=="__main__":
    sys.exit(main())
