import os
from typing import List, Dict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from models import Individuo, Motocicleta, Paquete
from reparto_knowledge import obtener_distancia

POSICIONES = ["frontal-baja", "frontal-alta", "trasera-baja", "trasera-alta"]


def ordenar_por_vecino_mas_cercano(paquetes_zona: List[str], distancias: Dict) -> List[str]:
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
    paquetes_por_id = {p.paquete_id: p for p in paquetes}
    combos = sorted({(g.moto_id, g.viaje_id) for g in individuo.genes})

    fig, ax = plt.subplots(figsize=(max(6.5, 2.3 * len(combos)), 4.8))
    ancho = 0.34
    x = list(range(len(combos)))

    def _pesos_pos(pos: str) -> List[float]:
        return [
            sum(paquetes_por_id[g.paquete_id].peso_kg for g in individuo.genes
                if g.moto_id == m and g.viaje_id == v and g.posicion == pos)
            for (m, v) in combos
        ]

    f_baja = _pesos_pos("frontal-baja")
    f_alta = _pesos_pos("frontal-alta")
    t_baja = _pesos_pos("trasera-baja")
    t_alta = _pesos_pos("trasera-alta")

    x_frontal = [i - ancho / 2 - 0.02 for i in x]
    x_trasera = [i + ancho / 2 + 0.02 for i in x]

    ax.bar(x_frontal, f_baja, width=ancho, label="Frontal-baja", color="#2b6cb0")
    ax.bar(x_frontal, f_alta, width=ancho, bottom=f_baja, label="Frontal-alta", color="#63b3ed")
    ax.bar(x_trasera, t_baja, width=ancho, label="Trasera-baja", color="#dd6b20")
    ax.bar(x_trasera, t_alta, width=ancho, bottom=t_baja, label="Trasera-alta", color="#f6ad55")

    for i in x:
        tot_f = f_baja[i] + f_alta[i]
        tot_t = t_baja[i] + t_alta[i]
        ax.text(x_frontal[i], tot_f + 0.35, f"{tot_f:.1f} kg", ha="center", va="bottom", fontsize=8, fontweight="bold", color="#1a365d")
        ax.text(x_trasera[i], tot_t + 0.35, f"{tot_t:.1f} kg", ha="center", va="bottom", fontsize=8, fontweight="bold", color="#7b341e")

    etiquetas = [f"{m}-V{v}" for (m, v) in combos]
    ax.set_xticks(x)
    ax.set_xticklabels(etiquetas)
    max_y = max([f_baja[i] + f_alta[i] for i in x] + [t_baja[i] + t_alta[i] for i in x] + [10])
    ax.set_ylim(0, max_y * 1.18)
    ax.set_ylabel("Peso total (kg)")
    ax.set_title("Balance de carga Frontal vs. Trasera por moto/viaje")
    ax.grid(axis="y", alpha=0.25)
    ax.legend(ncol=2, loc="upper right", fontsize=8.5)
    fig.tight_layout()
    fig.savefig(out_path, dpi=120)
    plt.close(fig)