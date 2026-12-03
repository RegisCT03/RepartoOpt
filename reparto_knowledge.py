"""
reparto_knowledge.py
Carga y consulta de la base de conocimiento del problema:
catálogo de motocicletas, matriz de distancias y dataset de paquetes.
"""

import json
import os
from functools import lru_cache
from typing import List, Dict

from models import Paquete, Motocicleta

DATOS_DIR = os.path.join(os.path.dirname(__file__), "datos")


def cargar_motos(path: str = None) -> List[Motocicleta]:
    path = path or os.path.join(DATOS_DIR, "motos_catalogo.json")
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return [Motocicleta(**m) for m in data]


def cargar_paquetes(path: str = None) -> List[Paquete]:
    path = path or os.path.join(DATOS_DIR, "paquetes_dataset.json")
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return [Paquete(**p) for p in data]


@lru_cache(maxsize=None)
def cargar_distancias(path: str = None) -> Dict:
    path = path or os.path.join(DATOS_DIR, "zonas_distancias.json")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def obtener_distancia(matriz_distancias: Dict, zona_a: str, zona_b: str) -> float:
    return matriz_distancias["distancias_km"][zona_a][zona_b]


def cargar_tipos(path: str = None) -> List[Dict]:
    """Catálogo de tipos de paquete (rangos de peso/volumen, fragilidad, etc.)."""
    path = path or os.path.join(DATOS_DIR, "tipos_paquete.json")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


@lru_cache(maxsize=None)
def cargar_parametros(path: str = None) -> Dict:
    """Parámetros de operación: jornada, velocidad promedio, tiempos de servicio y carga."""
    path = path or os.path.join(DATOS_DIR, "parametros_operacion.json")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)
