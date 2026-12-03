"""
repartoopt_result.py
Estructura y formatea la salida del AG en tablas listas para mostrar
en la interfaz (o en el reporte).
"""

from typing import List, Dict
from models import Individuo, Paquete, Motocicleta
from rutas import simular_rutas


def individuo_a_tabla(individuo: Individuo, paquetes: List[Paquete]) -> List[Dict]:
    """Convierte un individuo en una lista de filas (dict) para tabla HTML/reporte."""
    paquetes_por_id = {p.paquete_id: p for p in paquetes}
    filas = []
    for g in sorted(individuo.genes, key=lambda g: (g.moto_id, g.viaje_id, g.orden)):
        p = paquetes_por_id[g.paquete_id]
        filas.append({
            "paquete_id": g.paquete_id,
            "moto_id": g.moto_id,
            "viaje_id": g.viaje_id,
            "orden_entrega": g.orden,
            "posicion": g.posicion,
            "zona_entrega": p.zona_entrega,
            "peso_kg": p.peso_kg,
            "urgencia": p.urgencia,
            "fragil": p.fragil,
        })
    return filas


def detalle_rutas(individuo: Individuo, motos: List[Motocicleta],
                  paquetes: List[Paquete]) -> List[Dict]:
    """Por cada moto (y viaje): resumen de la ruta y detalle de cada entrega
    (orden, paquete, zona, distancia, hora de llegada, ventana y cumplimiento)."""
    rutas = simular_rutas(individuo, motos, paquetes)
    for ruta in rutas:
        ruta["litros"] = round(ruta["litros"], 3)
        ruta["entregas_a_tiempo"] = sum(1 for p in ruta["paradas"] if p["cumple"])
    return rutas


def resumen_individuo(individuo: Individuo, motos: List[Motocicleta],
                       paquetes: List[Paquete]) -> Dict:
    from genetic_algorithm import evaluar_variables
    return {
        "aptitud": round(individuo.aptitud, 3),
        "variables": {k: round(v, 2) for k, v in evaluar_variables(individuo, motos, paquetes).items()},
        "tabla": individuo_a_tabla(individuo, paquetes),
        "rutas": detalle_rutas(individuo, motos, paquetes),
    }


def formatear_mejores(mejores_3: List[Individuo], motos: List[Motocicleta],
                       paquetes: List[Paquete]) -> List[Dict]:
    return [resumen_individuo(ind, motos, paquetes) for ind in mejores_3]
