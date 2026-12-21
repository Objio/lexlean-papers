"""Compone los índices de la serie y comprueba su ruta de lectura. No usa la red."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import re

RAIZ = Path(__file__).resolve().parent
ESTADO = {
    "propuesta": "Propuesta", "revision": "Revisión",
    "resultado_finito": "Resultado finito", "prueba_formal": "Prueba formal",
    "protocolo": "Protocolo",
}
MATERIALES = {
    "nominal": ("Fronteras exactas en el universo completo", "formal/GlobalConsejo.lean"),
    "seleccion": ("Pérdida selectiva de respuestas", "metodo/seleccion.md"),
    "diseno": ("Plan de 10.240 lecturas", "papers/serie/potencia/plan_candidato.json"),
    "descartado": ("Ocho condiciones de nueve", "papers/serie/potencia/resultado_candidato.json"),
    "binomial": ("Cotejo de los nueve límites", "papers/serie/potencia/contraste_candidato.py"),
    "flujo": ("Las doce comparaciones", "metodo/ensayo.md"),
    "pares": ("Dos cadenas sintéticas", "pruebas/ensayo/datos_sinteticos.json"),
    "comparar": ("Reconstruir las tres fracciones", "pruebas/ensayo/control_ensayo.py"),
    "desempate": ("El dato que falta en un empate", "metodo/desempate.md"),
    "grupos": ("Recuento nominal en Lean", "formal/ConteoConsejo.lean"),
    "cotas": ("Cotas y fronteras en Lean", "formal/CosteConsejo.lean"),
    "registro": ("Perfiles y multiplicidades", "evidencia/consejo.json"),
    "perdida": ("Costes y acciones por grupo", "evidencia/coste-consejo.json"),
    "pdes": ("Plan de contraste del desempate", "plan/desempate-v1.json"),
    "administracion": ("Dos rutas y dos fechas", "metodo/administracion.md"),
    "enumerador": ("Método de enumeración", "conjeturas/administracion.py"),
    "rutas": ("Perfiles administrativos", "evidencia/administracion.json"),
    "calibrar": ("Réplica de la calibración", "metodo/calibracion.md"),
    "piloto": ("Resultados del piloto inicial", "papers/serie/potencia/curva.json"),
    "ajuste": ("Estadísticas de ajuste", "papers/serie/potencia/training_p5.json"),
    "validacion": ("Resultados en las nueve celdas", "papers/serie/potencia/validation_p5.json"),
    "control": ("Segundo cálculo de intervalos y potencia", "pruebas/estadistica/control_p5.py"),
    "simulacion": ("Control y repetición de las simulaciones", "pruebas/calibracion.py"),
    "pcal": ("Plan interno de calibración", "papers/serie/potencia/plan_calibracion_p5_v1.json"),
    "umbral": ("Caso de cinco votos", "demo/ejemplo_umbral.json"),
    "rubrica": ("Rúbrica de lectura", "evidencia/literatura/rubrica.md"),
    "muestra": ("Selección y exclusiones", "evidencia/literatura/alcance.md"),
    "fichas": ("Fichas de las obras", "evidencia/literatura/fichas.csv"),
    "literatura": ("Clasificación por dimensiones", "evidencia/literatura/clasificacion.csv"),
    "alcance": ("Alcance del material público", "evidencia/README.md"),
    "controles": ("Condiciones y dependencias", "metodo/dependencias.md"),
    "complemento": ("Diez transitorias y una disposición final", "metodo/disposiciones.md"),
    "cotejoDT": ("Cotejo geométrico de once pasajes", "evidencia/disposiciones.json"),
    "origen": ("Identidad documental", "evidencia/corpus/resumen.json"),
    "constitucion": ("Lectura del PDF constitucional", "evidencia/constitucion-2024.json"),
    "anclas": ("Comprobación de anclas", "docs/anclas.mjs"),
    "remisiones": ("Criterios de segmentación", "docs/segmentos.mjs"),
    "tiempo": ("Vigencia y corte temporal", "metodo/tiempo.md"),
    "incertidumbre": ("Respaldo y contradicción en Lean", "formal/Nucleo.lean"),
    "ejemplo": ("Expediente de tres partes", "metodo/derivacion.md"),
    "puente": ("De la fuente a la regla", "metodo/puente.md"),
    "caso": ("Valoración de la prueba", "metodo/expedientes.md"),
    "mutaciones": ("Alteraciones controladas del documento", "pruebas/mutaciones_constitucion.py"),
    "procedencia": ("Distintas premisas, el mismo código", "metodo/procedencia.md"),
    "entradas": ("Censo de los nueve perfiles", "evidencia/filas_procedencia.csv"),
    "cuentas": ("Límites de la reconstrucción", "evidencia/procedencia.json"),
    "fibras": ("Clases de entradas y abstención en Lean", "formal/Procedencia.lean"),
    "bits": ("Tamaño mínimo del alfabeto en Lean", "formal/Suplemento.lean"),
    "registro": ("Recuperación de lo declarado en Lean", "formal/Registro.lean"),
    "descarga": ("Verificar la descarga", "comprobar_revision.py"),
    "pdfCenso": ("Pruebas de instancia sobre el PDF", "evidencia/revision_pdf.json"),
    "ir": ("Preservación en Lean", "formal/ReviewIR.lean"),
    "contrato": ("Esquema de revisión", "contratos/review.schema.json"),
    "diagnostico": ("Conflictos en Lean", "formal/Diagnostico.lean"),
    "activar": ("Activación y prevalencia", "formal/Activacion.lean"),
    "derivacion": ("Entrada de la instancia", "ejemplos/derivacion/solicitud.json"),
    "lean": ("Instancia en Lean", "ejemplos/derivacion/instancia.lean"),
    "resultado": ("Resultados de la instancia", "ejemplos/derivacion/resultado.json"),
    "tesis": ("Dos fundamentos, un mismo fallo", "metodo/identificacion.md"),
    "teoremas": ("Ocho teoremas de identificación", "formal/Identificacion.lean"),
    "plan": ("Plan de identificación", "plan/identificacion-v1.json"),
    "histograma": ("Histograma de identificación", "evidencia/identificacion.json"),
    "enumerar": ("Enumeración de modelos", "conjeturas/identificacion.py"),
    "pruebas": ("Pruebas y controles negativos", "pruebas/identificacion.py"),
    "ensayo": ("Contraste de las valoraciones", "pruebas/derivacion.test.mjs"),
    "instancia": ("Controles por instancia", "pruebas/instancia.py"),
    "recuento": ("Recuento y testigos", "conjeturas/resultado.json"),
    "quorum": ("Quórum en Lean", "formal/Quorum.lean"),
    "protocolo": ("Recorrido de verificación", "PROGRAMA.md"),
    "potencia": ("Variación entre lectores", "evidencia/potencia/ejemplo_analitico.csv"),
    "ausencia": ("Caso de información insuficiente", "demo/ejemplo_falta.json"),
}

# Cada clave de sección está ligada a materiales concretos y lecturas complementarias.
RUTAS = {
    "P1.1": ("umbral quorum", "P4.2 P3.1"),
    "P1.2": ("muestra fichas", "P1.3"),
    "P1.3": ("rubrica fichas", "P1.4"),
    "P1.4": ("literatura rubrica", "P1.5 P5.1"),
    "P1.5": ("rubrica alcance", "P5.1 P5.7"),
    "P1.6": ("tesis plan teoremas", "P3.5 P5.3"),
    "P2.1": ("origen puente", "P2.2 P2.3"),
    "P2.2": ("origen constitucion tiempo", "P2.3 P5.2"),
    "P2.3": ("origen remisiones anclas complemento cotejoDT", "P2.4 P2.6"),
    "P2.4": ("caso ejemplo incertidumbre", "P3.2 P5.2"),
    "P2.5": ("puente mutaciones complemento", "P2.6 P5.1"),
    "P2.6": ("origen mutaciones alcance", "P3.1"),
    "P3.1": ("ir contrato", "P3.3 P2.4"),
    "P3.2": ("ir ausencia incertidumbre procedencia registro", "P3.3"),
    "P3.3": ("ir activar diagnostico", "P3.4 P3.5"),
    "P3.4": ("ir alcance instancia", "P3.5 P4.5"),
    "P3.5": ("teoremas tesis ejemplo derivacion lean resultado procedencia cuentas fibras bits", "P4.5 P5.3"),
    "P3.6": ("instancia ensayo pruebas procedencia entradas pdfCenso descarga", "P4.1"),
    "P4.1": ("plan protocolo", "P4.2 P4.3"),
    "P4.2": ("recuento quorum", "P4.3 P1.1"),
    "P4.3": ("desempate pdes nominal grupos cotas registro perdida", "P4.4 P4.6"),
    "P4.4": ("administracion enumerador rutas tiempo", "P4.5 P5.2"),
    "P4.5": ("histograma enumerar pruebas ensayo tesis", "P3.5 P5.3"),
    "P4.6": ("plan protocolo", "P5.1"),
    "P5.1": ("alcance rubrica", "P5.2 P5.3"),
    "P5.2": ("tiempo caso", "P5.3 P2.4"),
    "P5.3": ("tesis derivacion resultado", "P5.4 P3.5"),
    "P5.4": ("flujo pares comparar", "P5.5"),
    "P5.5": ("calibrar pcal piloto ajuste validacion control simulacion", "P5.6"),
    "P5.6": ("seleccion diseno descartado binomial potencia control calibrar", "P5.7"),
    "P5.7": ("alcance protocolo", "P1.5 P4.6"),
}
LIMITES = {
    "P2.3": "Se comparte el resumen de identidad y la lógica de lectura. Faltan los testigos originales de remisiones.",
    "P3.4": "Los controles por instancia son complementarios. No reproducen el lote histórico de 111 valoraciones.",
    "P4.3": "El navegador y los controles de Lean y Python estudian los modelos fijados. Interpretar el acto y la versión aplicables requiere revisión jurídica.",
    "P4.4": "Se repiten las dos enumeraciones. Las 8.960 evaluaciones históricas del motor pertenecen a un ensayo distinto.",
    "P4.5": "Se pueden repetir la identificación y el contraste de valoraciones. Los tiempos históricos son descriptivos.",
    "P5.4": "Reconstrucción de magnitudes a partir de hechos y referencias ficticios. La separación lógica del cálculo deja pendiente demostrar la custodia y el cegamiento.",
    "P5.5": "Se repitieron el piloto y las 240.000 simulaciones del seguimiento en el proyecto. La réplica con custodia externa sigue pendiente.",
}


def archivo(ruta):
    p=(RAIZ/ruta).resolve(strict=True)
    if p.relative_to(RAIZ).as_posix()!=ruta or not p.is_file():
        raise ValueError("Se esperaba un archivo local directo")
    return p


def digest(ruta):
    return sha256(archivo(ruta).read_bytes()).hexdigest()


def leer(ruta):
    return archivo(ruta).read_text(encoding="utf8")


def generar():
    guia=json.loads(leer("metodo/guia.json"))
    if [r["id"] for r in guia]!=list(RUTAS):
        raise ValueError("La guía y el índice divergen")
    estudios=[]
    for n in range(1,6):
        p="P"+str(n)
        ruta="papers/"+p+".md"
        texto=leer(ruta)
        if not texto.startswith("# ") or "Edición 2" not in texto:
            raise ValueError(p)
        estudios.append({"paper":p,"titulo":texto.splitlines()[0][2:],
                         "archivos":{f:digest(f) for f in (ruta,"papers/"+p+".pdf")}})
    secciones=[]
    for f in guia:
        k=f["id"]
        rotulo=f'{f["seccion"]}. {f["titulo"]}'
        if leer(f["evidencia"]).splitlines().count("## "+rotulo)!=1:
            raise ValueError("Sección ausente o no unívoca en "+k)
        ancla=re.sub(r"[^\w\- ]","",rotulo.lower()).replace(" ","-")
        claves,siguen=RUTAS[k]
        materiales=[]
        for clave in claves.split():
            titulo,ruta=MATERIALES[clave]
            materiales.append({"titulo":titulo,"ruta":ruta,"sha256":digest(ruta)})
        secciones.append({**f, "ancla":ancla, "etiqueta":ESTADO[f["estado"]],
                          "materiales":materiales, "seguir":siguen.split(),
                          "nota_de_replica":LIMITES.get(k,"")})
    registro=json.loads(leer("evidencia/identificacion.json"))
    if registro["plan_sha256"]!=digest("plan/identificacion-v1.json"):
        raise ValueError("Recuento vinculado a un plan distinto")
    contraste={"filas":4, "desacuerdos_sin_prioridad":1, "solicitudes":registro["solicitudes"],
               "plan_sha256":registro["plan_sha256"]}
    return {"edicion":2,"validacion_juridica":"pendiente","estudios":estudios,
            "secciones":secciones,"contraste":contraste,
            "desempate":json.loads(leer("evidencia/coste-consejo.json"))}


def construir_indice(catalogo):
    cuerpo=["# Guía de lectura de LEXLEAN RD", "",
            "Segunda edición · Cinco artículos en revisión · 31 secciones", "",
            "**¿Puede un sistema acertar todos los fallos por una razón equivocada?** "
            "En el [experimento de las dos reglas](metodo/identificacion.md) basta cambiar una condición del permiso. "
            "El fallo sigue igual en las cuatro combinaciones. La diferencia aparece al examinar qué regla se activó.",
            "", "[Explorar el caso y buscar por pregunta](https://objio.github.io/lexlean-papers/#biblioteca) · "
            "[Índice para programas](docs/conocimiento.json) · [Autoría y contribuciones](AUTORIA.md)", "",
            "Cada fila enlaza con el pasaje del manuscrito y un primer material de contraste. "
            "El índice interactivo añade premisas, ejemplos, límites y rutas de réplica. "
            "La etiqueta describe el alcance de la afirmación indicada en la guía, sin extenderlo a todo el artículo. "
            "Una prueba formal se refiere al modelo. La validación jurídica externa está pendiente."]
    for e in catalogo["estudios"]:
        p=e["paper"]
        cuerpo+=["",f'## {p} · {e["titulo"]}',"",
                 f"[Manuscrito](papers/{p}.md) · [PDF](papers/{p}.pdf)","",
                 "| Pregunta | Alcance | Material |","|---|---|---|"]
        for f in catalogo["secciones"]:
            if f["paper"]!=p:
                continue
            m=f["materiales"][0]
            cuerpo.append(f'| [{f["id"]} · {f["pregunta"]}]({f["evidencia"]}#{f["ancla"]}) '
                          f'| {f["etiqueta"]} | [{m["titulo"]}]({m["ruta"]}) |')
        notas=[f for f in catalogo["secciones"] if f["paper"]==p and f["nota_de_replica"]]
        if notas:
            cuerpo+=[""]+[f'- **{f["id"]}** · {f["nota_de_replica"]}' for f in notas]
    cuerpo+=["","## Repetir la comprobación", "",
             "Con Python 3.11 o posterior, desde la raíz de la copia, ejecute "
             "`python -B pruebas/serie.py` para contrastar la guía con los dos índices, las secciones y las huellas. "
             "Para verificar los resultados use el [protocolo del laboratorio](PROGRAMA.md). "
             "Una huella comprueba la identidad de los bytes de la copia, sin certificar sus afirmaciones."]
    return "\n".join(cuerpo)+"\n"


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("--emitir",action="store_true",help="Regenerar INDICE.md y docs/conocimiento.json")
    args=cli.parse_args()
    cat=generar()
    for ruta,contenido in (("INDICE.md",construir_indice(cat)),
                           ("docs/conocimiento.json",json.dumps(cat,ensure_ascii=False,indent=2)+"\n")):
        p=RAIZ/ruta
        if p.resolve().relative_to(RAIZ).as_posix()!=ruta or p.is_symlink():
            raise ValueError("Ruta indirecta")
        if args.emitir:
            p.write_text(contenido,encoding="utf8",newline="\n")
        elif p.read_bytes()!=contenido.encode("utf8"):
            raise SystemExit("Índice desactualizado en "+ruta)
    print(len(cat["estudios"]),"artículos y",len(cat["secciones"]),"secciones")
