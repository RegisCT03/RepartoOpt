"""
repartoopt_core.py
Orquesta un escenario completo: carga datos, ejecuta el AG,
genera las gráficas y prepara los resultados formateados.
"""

import os
from typing import Dict

from reparto_knowledge import cargar_motos, cargar_paquetes
from genetic_algorithm import ejecutar_ag
from repartoopt_result import formatear_mejores
from utils import graficar_evolucion_aptitud, graficar_evolucion_variables, graficar_balance_carga
from config import AG_CONFIG_DEFECTO, OUTPUT_DIR


def ejecutar_escenario(motos_path: str = None, paquetes_path: str = None,
                        ag_config: Dict = None, escenario_nombre: str = "escenario_1",
                        paquetes_lista=None) -> Dict:
    ag_config = ag_config or AG_CONFIG_DEFECTO

    motos = cargar_motos(motos_path)
    paquetes = paquetes_lista if paquetes_lista else cargar_paquetes(paquetes_path)

    resultado = ejecutar_ag(
        paquetes, motos,
        tam_poblacion=ag_config["tam_poblacion"],
        generaciones=ag_config["generaciones"],
        prob_cruza=ag_config["prob_cruza"],
        prob_mutacion=ag_config["prob_mutacion"],
        pesos=ag_config["pesos"],
    )

    out_dir = os.path.join(OUTPUT_DIR, escenario_nombre)
    os.makedirs(out_dir, exist_ok=True)

    ruta_aptitud = os.path.join(out_dir, "evolucion_aptitud.png")
    ruta_variables = os.path.join(out_dir, "evolucion_variables.png")
    ruta_balance = os.path.join(out_dir, "balance_mejor.png")

    graficar_evolucion_aptitud(
        resultado["historial_aptitud"]["mejor"],
        resultado["historial_aptitud"]["peor"],
        resultado["historial_aptitud"]["promedio"],
        ruta_aptitud,
    )
    graficar_evolucion_variables(resultado["historial_variables"], ruta_variables)
    graficar_balance_carga(resultado["mejores_3"][0], motos, paquetes, ruta_balance)

    mejores_formateados = formatear_mejores(resultado["mejores_3"], motos, paquetes)

    return {
        "escenario": escenario_nombre,
        "mejores_3": mejores_formateados,
        "graficas": {
            "aptitud": ruta_aptitud,
            "variables": ruta_variables,
            "balance": ruta_balance,
        },
    }


if __name__ == "__main__":
    res = ejecutar_escenario(escenario_nombre="escenario_demo")
    print("Mejor aptitud encontrada:", res["mejores_3"][0]["aptitud"])
    print("Variables del mejor individuo:", res["mejores_3"][0]["variables"])
    print("Gráficas generadas en:", res["graficas"])
