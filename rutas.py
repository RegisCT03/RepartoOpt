"""
rutas.py
Simula cada ruta de entrega (una por moto y viaje): calcula la distancia entre
cada par de puntos consecutivos, la hora de llegada a cada parada y verifica
si se cumple la ventana de tiempo de cada paquete.
"""

from typing import List, Dict

from models import Individuo, Motocicleta, Paquete, hora_a_min, min_a_hora
from reparto_knowledge import cargar_distancias, cargar_parametros, obtener_distancia


def simular_rutas(individuo: Individuo, motos: List[Motocicleta],
                  paquetes: List[Paquete], distancias: Dict = None,
                  params: Dict = None) -> List[Dict]:
    """Devuelve una lista de rutas (una por moto/viaje) con el detalle de cada parada.

    Modelo de tiempo:
      - La moto sale de BASE `tiempo_carga_min` después de que está disponible
        (inicio de la jornada, o regreso del viaje anterior).
      - Tiempo de traslado = distancia / velocidad promedio.
      - Si llega antes de que abra la ventana, espera hasta `ventana_inicio`.
      - La entrega cumple si empieza a más tardar en `ventana_fin`.
      - Cada entrega toma `tiempo_servicio_min`.
    """
    distancias = distancias or cargar_distancias()
    params = params or cargar_parametros()
    inicio_jornada = hora_a_min(params["hora_inicio_jornada"])
    velocidad = params["velocidad_promedio_kmh"]
    t_servicio = params["tiempo_servicio_min"]
    t_carga = params["tiempo_carga_min"]
    paquetes_por_id = {p.paquete_id: p for p in paquetes}

    rutas = []
    for moto in motos:
        viajes = sorted({g.viaje_id for g in individuo.genes if g.moto_id == moto.moto_id})
        disponible = inicio_jornada
        for viaje in viajes:
            genes = sorted(
                [g for g in individuo.genes if g.moto_id == moto.moto_id and g.viaje_id == viaje],
                key=lambda g: (g.orden, g.paquete_id))

            salida = disponible + t_carga
            t = salida
            actual = "BASE"
            dist_total = 0.0
            peso = 0.0
            volumen = 0.0
            paradas = []

            for i, g in enumerate(genes, start=1):
                p = paquetes_por_id[g.paquete_id]
                d = obtener_distancia(distancias, actual, p.zona_entrega)
                dist_total += d
                t += d / velocidad * 60
                llegada = t
                espera = max(0.0, p.ventana_inicio_min - llegada)
                atencion = llegada + espera
                cumple = atencion <= p.ventana_fin_min + 1e-9
                peso += p.peso_kg
                volumen += p.volumen_m3
                paradas.append({
                    "orden": i,
                    "paquete_id": p.paquete_id,
                    "tipo": p.tipo,
                    "zona": p.zona_entrega,
                    "urgencia": p.urgencia,
                    "fragil": p.fragil,
                    "posicion": g.posicion,
                    "peso_kg": p.peso_kg,
                    "dist_anterior_km": round(d, 2),
                    "llegada": min_a_hora(llegada),
                    "llegada_min": llegada,
                    "espera_min": round(espera, 1),
                    "ventana": f"{p.ventana_inicio}-{p.ventana_fin}",
                    "cumple": cumple,
                })
                t = atencion + t_servicio
                actual = p.zona_entrega

            d_regreso = obtener_distancia(distancias, actual, "BASE")
            dist_total += d_regreso
            regreso = t + d_regreso / velocidad * 60
            disponible = regreso

            rutas.append({
                "moto_id": moto.moto_id,
                "viaje_id": viaje,
                "salida": min_a_hora(salida),
                "regreso": min_a_hora(regreso),
                "distancia_km": round(dist_total, 2),
                "litros": dist_total / moto.consumo_km_por_litro,
                "peso_kg": round(peso, 2),
                "carga_peso_pct": round(peso / moto.capacidad_peso_kg * 100, 1),
                "carga_volumen_pct": round(volumen / moto.capacidad_volumen_m3 * 100, 1),
                "paradas": paradas,
            })
    return rutas
