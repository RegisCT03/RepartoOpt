"""
app.py
Rutas principales de la aplicación web de RepartoOpt.
"""

import json
import os

from flask import Blueprint, render_template, request, send_file

from config import AG_CONFIG_DEFECTO
from models import Paquete, hora_a_min
from repartoopt_core import ejecutar_escenario
from reparto_knowledge import cargar_motos, cargar_paquetes, cargar_distancias, DATOS_DIR

bp = Blueprint("main", __name__)

URGENCIAS_VALIDAS = {"alta", "media", "baja"}


def _leer_paquetes_subidos(archivo):
    """Lee la lista de paquetes (JSON) que entrega el usuario y la valida.
    Devuelve (lista_de_paquetes, mensaje_de_error)."""
    try:
        datos = json.load(archivo)
    except Exception:
        return None, "El archivo no es un JSON válido."
    if not isinstance(datos, list) or not datos:
        return None, "El JSON debe ser una lista con al menos un paquete."

    zonas = set(cargar_distancias()["zonas"]) - {"BASE"}
    motos = cargar_motos()
    peso_max = max(m.capacidad_peso_kg for m in motos)
    vol_max = max(m.capacidad_volumen_m3 for m in motos)

    paquetes = []
    for i, d in enumerate(datos, start=1):
        try:
            p = Paquete(**d)
            hora_a_min(p.ventana_inicio), hora_a_min(p.ventana_fin)
        except (TypeError, ValueError, AttributeError) as e:
            return None, f"Paquete #{i} inválido: revisa los campos y el formato de hora HH:MM ({e})."
        if p.urgencia not in URGENCIAS_VALIDAS:
            return None, f"Paquete #{i}: urgencia debe ser alta, media o baja."
        if p.zona_entrega not in zonas:
            return None, f"Paquete #{i}: la zona '{p.zona_entrega}' no existe (válidas: {', '.join(sorted(zonas))})."
        if p.peso_kg <= 0 or p.volumen_m3 <= 0 or p.peso_kg > peso_max or p.volumen_m3 > vol_max:
            return None, f"Paquete #{i}: peso o volumen fuera de la capacidad de las motocicletas."
        if p.ventana_inicio_min > p.ventana_fin_min:
            return None, f"Paquete #{i}: la ventana de tiempo termina antes de empezar."
        paquetes.append(p)

    if len({p.paquete_id for p in paquetes}) != len(paquetes):
        return None, "Hay paquetes con paquete_id repetido."
    return paquetes, None


@bp.route("/")
def index():
    motos = cargar_motos()
    paquetes = cargar_paquetes()
    return render_template("index.html", motos=motos, paquetes=paquetes)


@bp.route("/descargar/paquetes_ejemplo")
def descargar_ejemplo():
    return send_file(os.path.join(DATOS_DIR, "paquetes_dataset.json"),
                     as_attachment=True, download_name="paquetes_ejemplo.json")


@bp.route("/configurar", methods=["GET", "POST"])
def configurar():
    if request.method == "POST":
        paquetes_lista = None
        archivo = request.files.get("paquetes_json")
        if archivo and archivo.filename:
            paquetes_lista, error = _leer_paquetes_subidos(archivo)
            if error:
                return render_template("configuracion.html", config=AG_CONFIG_DEFECTO, error=error)

        ag_config = {
            "tam_poblacion": int(request.form.get("tam_poblacion", AG_CONFIG_DEFECTO["tam_poblacion"])),
            "generaciones": int(request.form.get("generaciones", AG_CONFIG_DEFECTO["generaciones"])),
            "prob_cruza": float(request.form.get("prob_cruza", AG_CONFIG_DEFECTO["prob_cruza"])),
            "prob_mutacion": float(request.form.get("prob_mutacion", AG_CONFIG_DEFECTO["prob_mutacion"])),
            "pesos": AG_CONFIG_DEFECTO["pesos"],
        }
        resultado = ejecutar_escenario(ag_config=ag_config, escenario_nombre="escenario_web",
                                       paquetes_lista=paquetes_lista)
        return render_template("resultados.html", resultado=resultado)

    return render_template("configuracion.html", config=AG_CONFIG_DEFECTO, error=None)


@bp.route("/resultados")
def resultados():
    resultado = ejecutar_escenario(escenario_nombre="escenario_web")
    return render_template("resultados.html", resultado=resultado)
