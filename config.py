"""
config.py
Parámetros por defecto del Algoritmo Genético y de la aplicación.
"""

AG_CONFIG_DEFECTO = {
    "tam_poblacion": 80,
    "generaciones": 120,
    "prob_cruza": 0.85,
    "prob_mutacion": 0.10,
    "pesos": {"w1": 0.4, "w2": 0.4, "w3": 0.1, "w4": 0.1, "w5": 2.0},
}

OUTPUT_DIR = "static/resultados"
SECRET_KEY = "reparto-opt-dev-key"
