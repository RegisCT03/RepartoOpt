"""
utils.py
Funciones auxiliares: cálculo de rutas/distancias y generación de gráficas
de resultados (evolución de aptitud, evolución de variables, balance de carga).
"""

import os
from typing import List, Dict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from models import Individuo, Motocicleta, Paquete
from reparto_knowledge import obtener_distancia

POSICIONES = ["frontal-baja", "frontal-alta", "trasera-baja", "trasera-alta"]


def ordenar_por_vecino_mas_cercano(paquetes_zona: List[str], distancias: Dict) -> List[str]:
    """Genera un orden de entrega aproximado (heurística de vecino más cercano) a
    partir de BASE, usado para reparar/asignar el campo 'orden' de cada gen."""
    restantes = paquetes_zona[:]
    actual = "BASE"
    ruta = []
    while restantes:
        siguiente = min(restantes, key=lambda z: obtener_distancia(distancias, actual, z))
        ruta.append(siguiente)
        restantes.remove(siguiente)
        actual = siguiente
    return ruta


def distancia_ruta(zonas_en_orden: List[str], distancias: Dict) -> float:
    """Distancia total BASE -> z1 -> z2 -> ... -> zn -> BASE."""
    if not zonas_en_orden:
        return 0.0
    total = 0.0
    actual = "BASE"
    for z in zonas_en_orden:
        total += obtener_distancia(distancias, actual, z)
        actual = z
    total += obtener_distancia(distancias, actual, "BASE")
    return total


def graficar_evolucion_variables(historial: Dict[str, List[float]], out_path: str):
    """historial = {'Aprovechamiento': [...], 'Urgencias': [...], 'Combustible': [...], 'Balance': [...]}"""
    n = len(historial)
    fig, axes = plt.subplots(1, n, figsize=(5 * n, 4))
    if n == 1:
        axes = [axes]
    for ax, (nombre, valores) in zip(axes, historial.items()):
        ax.plot(valores, color="#2b6cb0")
        ax.set_title(nombre)
        ax.set_xlabel("Generación")
        ax.set_ylabel(nombre)
        ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(out_path, dpi=120)
    plt.close(fig)


def graficar_evolucion_aptitud(mejores: List[float], peores: List[float],
                                promedios: List[float], out_path: str):
    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.plot(mejores, label="Mejor", color="#2f855a")
    ax.plot(promedios, label="Promedio", color="#d69e2e")
    ax.plot(peores, label="Peor", color="#c53030")
    ax.set_xlabel("Generación")
    ax.set_ylabel("Aptitud")
    ax.set_title("Evolución de la aptitud")
    ax.legend()
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(out_path, dpi=120)
    plt.close(fig)


def graficar_balance_carga(individuo: Individuo, motos: List[Motocicleta],
                            paquetes: List[Paquete], out_path: str):
    """Gráfica de barras: peso total por zona del compartimento, por cada moto/viaje usado."""
    paquetes_por_id = {p.paquete_id: p for p in paquetes}
    combos = sorted({(g.moto_id, g.viaje_id) for g in individuo.genes})

    fig, ax = plt.subplots(figsize=(max(6, 2.2 * len(combos)), 4.5))
    ancho = 0.8 / max(len(POSICIONES), 1)
    colores = ["#4299e1", "#63b3ed", "#f6ad55", "#ed8936"]

    for idx_pos, pos in enumerate(POSICIONES):
        valores = []
        for (moto_id, viaje_id) in combos:
            genes_grupo = [g for g in individuo.genes
                           if g.moto_id == moto_id and g.viaje_id == viaje_id and g.posicion == pos]
            peso = sum(paquetes_por_id[g.paquete_id].peso_kg for g in genes_grupo)
            valores.append(peso)
        posiciones_x = [i + idx_pos * ancho for i in range(len(combos))]
        ax.bar(posiciones_x, valores, width=ancho, label=pos, color=colores[idx_pos % len(colores)])

    etiquetas = [f"{m}-V{v}" for (m, v) in combos]
    ax.set_xticks([i + 1.5 * ancho for i in range(len(combos))])
    ax.set_xticklabels(etiquetas)
    ax.set_ylabel("Peso (kg)")
    ax.set_title("Balance de carga por moto/viaje (mejor individuo)")
    ax.legend()
    fig.tight_layout()
    fig.savefig(out_path, dpi=120)
    plt.close(fig)
