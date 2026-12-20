"""Prueba de las reglas de desempate y de la información que falta."""
from pathlib import Path
import json
import re
import sys
from hashlib import sha256

if not __debug__:
    raise SystemExit("Ejecutar sin optimización")
raiz=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(raiz))
from comprobar_caso import _lean

lean=sys.argv[1] if len(sys.argv)>1 else "lean"
firma="109eb138d73beb496d5f195073076575ef1c413f5b1023583e7f59714193ded7"
assert sha256((raiz/"plan/desempate-v1.json").read_bytes()).hexdigest()==firma
recuento=json.loads((raiz/"evidencia/coste-consejo.json").read_bytes())
assert recuento["plan_sha256"]==firma
general=(raiz/"formal/Consejo.lean").read_text(encoding="utf8")
coste=(raiz/"formal/CosteConsejo.lean").read_text(encoding="utf8")
assert general.startswith("import Std\n") and coste.startswith("import Consejo\n")
conteo=(raiz/"formal/ConteoConsejo.lean").read_text(encoding="utf8")
assert conteo.startswith("import CosteConsejo\n")
universo=(raiz/"formal/GlobalConsejo.lean").read_text(encoding="utf8")
assert universo.startswith("import ConteoConsejo\n")
nombres_d=["universo_longitud","miembro_universo","universo_nodup","positivo_equiv","peso_nominal","descomponer_amplio","descomponer_restringido","coste_nominal_amplio","coste_nominal_restringido","cota_nominal_amplio","cota_nominal_restringido","testigo_amplio_rechazar","testigo_restringido_rechazar","puntos_nominales_amplio_realizables","puntos_nominales_restringido_realizables","frontera_nominal_amplio","frontera_nominal_restringido"]
nombres_c=["contar_eq_countP","longitud_palabras","mem_palabras","palabras_sin_duplicados","sum_cantidades","peso_observacion","peso_grupo1_si","peso_grupo1_no","peso_grupo2_si","peso_grupo2_no","peso_grupo3_si","peso_grupo3_no","total_nominal"]
nombres_a=["umbral_implica_restringido","restringido_implica_amplio","diferencia_amplio_restringido","diferencia_restringido_umbral","diferencia_amplio_umbral","inversion_presidencial","intercambio_conserva_totales","intercambio_suprime_discrepancia","testigo","testigo_intercambiado","testigo_sin_quorum","no_equivalencia"]
nombres_b=["acierta_opuestos","intercambio_observacion","imposible_amplio","imposible_restringido","emitir_acierta","umbral_por_totales","umbral_no_abstiene","amplio_con_presidencia","restringido_con_presidencia","coste_balanceado","puro_favorable","puro_desfavorable","testigos_grupos","testigos_grupos_amplios","testigo_grupo3","amplio_fuera_mixtos","restringido_fuera_mixtos","perdida_amplio_mixtos","perdida_restringido_mixtos","cota_amplio","cota_restringido","minimo_amplio_sin_abstenciones","minimo_restringido_sin_abstenciones","tablaTres_acierta_fuera","tablaDos_acierta_fuera","puntos_amplio_exhaustivos","puntos_restringido_exhaustivos","puntos_amplio_realizables","puntos_restringido_realizables","conjuntos_puntos_amplio","conjuntos_puntos_restringido","no_dominacion","alcanza_minimo_amplio","alcanza_minimo_restringido","frontera_amplio_no_dominada","frontera_restringido_no_dominada"]
esperados=[]
for prefijo,contenido,nombres in [("ConsejoP4",general,nombres_a),("ConsejoP4.Coste",coste,nombres_b),("ConsejoP4.Conteo",conteo,nombres_c),("ConsejoP4.Global",universo,nombres_d)]:
    assert re.findall(r"^theorem (\w+)",contenido,re.M)==nombres
    assert re.findall(r"^#print axioms (\w+)",contenido,re.M)==nombres
    esperados.extend(prefijo+"."+n for n in nombres)

texto=general+"\n"+coste.removeprefix("import Consejo\n")+"\n"+conteo.removeprefix("import CosteConsejo\n")+"\n"+universo.removeprefix("import ConteoConsejo\n")
assert not re.search(r"\b(sorry|admit|axiom|extern|partial|native_decide|unsafe|run_cmd)\b",texto)
# La lista calculada por enumeración sirve de objetivo, sin importar código externo.
for nombre,regla in [("Amplio","amplio"),("Restringido","restringido")]:
    exp,=[c for c in recuento["experimentos"] if c["predicado"]==regla and not c["voto_presidencial_observado"]]
    puntos=[(p["abstenciones"],p["errores"]) for p in exp["frontera"]]
    assert all(type(x) is int and 0<=x<=8748 for par in puntos for x in par)
    texto+="\nexample : ConsejoP4.Coste.puntos"+nombre+" = "+str(puntos)+" := by rfl\n"
r=_lean(lean,texto)
salida=r.stdout+r.stderr
assert r.returncode==0,salida[:1600]+salida[-1500:]
filas=salida.strip().splitlines()
assert len(filas)==len(esperados),[len(filas),len(esperados),salida[:850],salida[-950:]]
libres=0
for titulo,fila in zip(esperados,filas):
    prefijo="'"+titulo+"' "
    assert fila.startswith(prefijo),fila
    resto=fila.removeprefix(prefijo)
    if resto=="does not depend on any axioms":
        libres+=1
    else:
        m=re.fullmatch(r"depends on axioms: \[([^\]]+)\]",resto)
        assert m and set(m.group(1).split(", "))<={"propext","Classical.choice","Quot.sound"},fila

negativos="""
open ConsejoP4 ConsejoP4.Coste
example : restringido .segunda true 2 3 := by
  simp [restringido, quorum, presentes, favorables, negativos]

example : amplio .segunda false 3 2 := by
  simp [amplio, quorum, presentes, favorables, negativos]

example : umbral .primera true 4 0 := by
  simp [umbral, quorum, presentes, favorables]

example : acierta .admitir True ∧ acierta .admitir False := by
  simp [acierta]

example : erroresGrupo .rechazar 35 35 = 0 := by
  simp [erroresGrupo]

example : abstencionesGrupo .abstenerse 35 35 = 35 := by
  simp [abstencionesGrupo]

example : (210, 175) ∈ puntosAmplio := by
  simp [puntosAmplio]

example : observacion .segunda true 2 3 = observacion .segunda false 2 3 := by
  simp [observacion, presentes, favorables]
open ConsejoP4.Conteo

-- Certificados deliberadamente falsos, verificar fuera de la compilación normal.
example : contar 7 3 4 0 = 34 := by decide
example : contar 7 2 3 2 = 209 := by decide
example : contar 7 3 3 2 = 1 := by decide
example : 2 * 2 * (palabras 7).length = 8747 := by
  rw [longitud_palabras]
  decide


open ConsejoP4.Coste ConsejoP4.Global

-- Ambas cotas se alcanzan. Subir en uno cualquiera de ellas es falso.
example : 561 ≤ 2 * erroresNominales false
    (tablaTres .rechazar .rechazar .rechazar) +
    abstencionesNominales (tablaTres .rechazar .rechazar .rechazar) := by
  rw [testigo_amplio_rechazar.1, testigo_amplio_rechazar.2]
  decide

example : 141 ≤ 2 * erroresNominales true
    (tablaDos .rechazar .rechazar) +
    abstencionesNominales (tablaDos .rechazar .rechazar) := by
  rw [testigo_restringido_rechazar.1, testigo_restringido_rechazar.2]
  decide

"""
assert negativos.count("example :")==14
r=_lean(lean,texto+"\n"+negativos)
fallos=re.split(r"error(?:\([^)]+\))?:",r.stdout+r.stderr)[1:]
assert r.returncode and len(fallos)==14 and all("⊢ False" in fallo for fallo in fallos[:8]),(r.stdout+r.stderr)[-1650:]
assert all("decide" in fallo and "false" in fallo.lower() for fallo in fallos[8:]),str(fallos[8:])[:900]
print(len(esperados),"teoremas de desempate, pérdida y perfiles nominales,",libres,"sin dependencias axiomáticas, dos listas y catorce falsos rechazados.")
