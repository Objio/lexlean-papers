# Primer recorrido verificable

**20 de diciembre de 2026 · Protocolo lexleanrd.laboratorio/1**

¿Y si la prueba que falta fuera justo la que cambia el sentido de la decisión? En el ejemplo de tres partes el mapa muestra la regla que prohíbe, la que permite y la razón por la que prevalece la primera. Una excepción probada activa el permiso. Refutar el aviso deja al modelo sin una conclusión sobre ese acto. En ambos escenarios cambia una sola valoración.

La búsqueda cuenta cambios dentro del conjunto elegido de hechos. Preserva las reglas y las restantes valoraciones. Una hipótesis sirve para identificar qué investigar. Acreditar el hecho requiere su propio examen de la prueba.

## Qué quedó en rojo

| Ensayo observado | Efecto previo | Control reproducible |
|---|---|---|
| Entregar una huella inventada | El primer verificador la aceptó. B0 falló al exigir su rechazo y detuvo B1 y B2. | [Recalcular la huella y comprobar los bloqueos](../pruebas/etapas.py) |
| Pedir la traza de procedencia antes de implementarla | Falló la comprobación en Lean. B1 bloqueó B3. | [Coherencia y procedencia](../pruebas/nucleo.py) |
| Cambiar una entrada mientras se calcula su recibo | Una modificación podía afectar la salida. | [Pruebas del intercambio](../pruebas/puente.test.mjs) |
| Partir una remisión al cambiar de línea | Cinco falsas cabeceras elevaron de 613 a 618 el número de segmentos. | [Comprobar referencias internas y folios](../pruebas/lector.test.mjs) |

El [recibo de la ejecución](../docs/evidencia.json) identifica el plan, el estado, los controles y las huellas de cada una de las nueve etapas técnicas. Lea el [protocolo para repetirlo](../PROGRAMA.md). Cada control puede agrupar muchas comprobaciones. La prueba del navegador se ejecuta a 1.366, 390 y 320 píxeles de ancho. El semáforo de la interfaz separa el recibo publicado de cualquier ensayo local de un fallo.

## Repetición opcional con la Constitución dominicana de 2024

1. Descargue la [edición del Tribunal Constitucional](https://tribunalsitestorage.blob.core.windows.net/media/60020/constitucion-de-la-republica-dominicana-2024.pdf) y guárdela como `constitucion-2024.pdf`. Se requiere el mismo archivo. Si su huella cambia, el ensayo se detiene.
2. Abra el lector de la aplicación. Cargue el PDF y use **Descargar LexLeanRD** para obtener la exportación completa. Guárdela como `salida.json`. Conserve ambos archivos fuera del control de versiones.
3. Ejecute desde la raíz del repositorio con las rutas locales de ambos archivos.

```sh
python -B pruebas/constitucion.py constitucion-2024.pdf salida.json
python -B pruebas/mutaciones_constitucion.py constitucion-2024.pdf salida.json
```

[Resultado de referencia](constitucion-2024.json) · 96 páginas físicas y folios impresos del 3 al 98. Se localizaron los 278 identificadores de artículo y 335 subdivisiones. Los pasajes se superponen. Nueve tienen una correspondencia candidata, 578 carecen de correspondencia, 25 tienen ancla sin tipo y uno quedó en cuarentena. La referencia 69.10 está en la página 24 del archivo, folio impreso 26.

El segundo control exige el rechazo de siete alteraciones concretas en el texto, el localizador de página, el folio, la unicidad, la norma, la admisión y la huella del PDF. El ensayo se refiere a esta exportación y a estos defectos. La preservación completa del sentido del documento, su vigencia y la aplicación de la norma a un caso requieren otra evaluación. No se emplean expedientes privados.

## Lectura para agentes

Use `plan/etapas.json` como contrato y `docs/evidencia.json` como salida para contrastar. Una etapa bloqueada carece de resultado. Recalcule antes de informar un color. Mantenga la validación jurídica y la aceptación académica como estados independientes. Para la prueba documental compare el objeto de salida con `evidencia/constitucion-2024.json`, sin inferir la autoridad de una regla de su posición o su huella.
