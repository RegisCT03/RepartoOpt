"""
genetic_algorithm.py
Núcleo del Algoritmo Genético para RepartoOpt:
inicialización, función de aptitud, selección, cruza, mutación y poda.
"""

import random
from typing import List, Dict, Tuple

from models import Paquete, Motocicleta, Gen, Individuo
from utils import POSICIONES
from reparto_knowledge import obtener_distancia
from rutas import simular_rutas


# ---------------------------------------------------------------------------
# 1. Inicialización
# ---------------------------------------------------------------------------

def generar_individuo(paquetes: List[Paquete], motos: List[Motocicleta]) -> Individuo:
    genes = []
    for p in paquetes:
        moto = random.choice(motos)
        viaje = random.randint(1, moto.viajes_max_por_dia)
        posicion = random.choice(POSICIONES)
        genes.append(Gen(p.paquete_id, moto.moto_id, viaje, posicion, orden=random.random()))
    individuo = Individuo(genes=genes)
    return reparar_individuo(individuo, paquetes, motos)


def inicializar_poblacion(tam_poblacion: int, paquetes: List[Paquete],
                           motos: List[Motocicleta]) -> List[Individuo]:
    return [generar_individuo(paquetes, motos) for _ in range(tam_poblacion)]


# ---------------------------------------------------------------------------
# 2. Reparación (garantiza que cada individuo respete la capacidad de las motos)
# ---------------------------------------------------------------------------

def _peso_volumen_grupo(genes_grupo, paquetes_por_id):
    peso = sum(paquetes_por_id[g.paquete_id].peso_kg for g in genes_grupo)
    volumen = sum(paquetes_por_id[g.paquete_id].volumen_m3 for g in genes_grupo)
    return peso, volumen


def reparar_individuo(individuo: Individuo, paquetes: List[Paquete],
                       motos: List[Motocicleta]) -> Individuo:
    paquetes_por_id = {p.paquete_id: p for p in paquetes}
    motos_por_id = {m.moto_id: m for m in motos}
    combos = [(m.moto_id, v) for m in motos for v in range(1, m.viajes_max_por_dia + 1)]

    cambiado = True
    intentos = 0
    while cambiado and intentos < 50:
        cambiado = False
        intentos += 1
        for (moto_id, viaje_id) in combos:
            grupo = [g for g in individuo.genes if g.moto_id == moto_id and g.viaje_id == viaje_id]
            moto = motos_por_id[moto_id]
            peso, volumen = _peso_volumen_grupo(grupo, paquetes_por_id)

            while (peso > moto.capacidad_peso_kg or volumen > moto.capacidad_volumen_m3) and grupo:
                # Se saca el paquete más pesado del grupo sobrecargado
                gen_a_mover = max(grupo, key=lambda g: paquetes_por_id[g.paquete_id].peso_kg)
                grupo.remove(gen_a_mover)
                pkt = paquetes_por_id[gen_a_mover.paquete_id]

                # Buscar otra combinación moto/viaje con espacio suficiente
                destino = None
                for (m2_id, v2) in combos:
                    if (m2_id, v2) == (moto_id, viaje_id):
                        continue
                    grupo2 = [g for g in individuo.genes if g.moto_id == m2_id and g.viaje_id == v2]
                    p2, vol2 = _peso_volumen_grupo(grupo2, paquetes_por_id)
                    m2 = motos_por_id[m2_id]
                    if (p2 + pkt.peso_kg <= m2.capacidad_peso_kg and
                            vol2 + pkt.volumen_m3 <= m2.capacidad_volumen_m3):
                        destino = (m2_id, v2)
                        break

                if destino is None:
                    # No hay espacio en ningún lado: se deja en el grupo con menor sobrecarga relativa
                    destino = (moto_id, viaje_id)

                gen_a_mover.moto_id, gen_a_mover.viaje_id = destino
                cambiado = True
                peso, volumen = _peso_volumen_grupo(
                    [g for g in individuo.genes if g.moto_id == moto_id and g.viaje_id == viaje_id],
                    paquetes_por_id)
                grupo = [g for g in individuo.genes if g.moto_id == moto_id and g.viaje_id == viaje_id]

    _normalizar_orden(individuo)
    return individuo


def _normalizar_orden(individuo: Individuo):
    """Renumera 'orden' como 1..n dentro de cada moto/viaje, conservando el orden
    relativo que tengan los genes (el orden de entrega lo evoluciona el AG)."""
    combos = {(g.moto_id, g.viaje_id) for g in individuo.genes}
    for (moto_id, viaje_id) in combos:
        grupo = sorted([g for g in individuo.genes
                        if g.moto_id == moto_id and g.viaje_id == viaje_id],
                       key=lambda g: (g.orden, g.paquete_id))
        for i, g in enumerate(grupo, start=1):
            g.orden = i


# ---------------------------------------------------------------------------
# 3. Variables a optimizar
# ---------------------------------------------------------------------------

def calcular_aprovechamiento(individuo: Individuo, motos: List[Motocicleta],
                              paquetes: List[Paquete]) -> float:
    paquetes_por_id = {p.paquete_id: p for p in paquetes}
    motos_por_id = {m.moto_id: m for m in motos}
    combos = {(g.moto_id, g.viaje_id) for g in individuo.genes}
    if not combos:
        return 0.0
    ratios = []
    for (moto_id, viaje_id) in combos:
        grupo = [g for g in individuo.genes if g.moto_id == moto_id and g.viaje_id == viaje_id]
        peso, volumen = _peso_volumen_grupo(grupo, paquetes_por_id)
        moto = motos_por_id[moto_id]
        ratio_peso = peso / moto.capacidad_peso_kg
        ratio_vol = volumen / moto.capacidad_volumen_m3
        ratios.append((ratio_peso + ratio_vol) / 2)
    return (sum(ratios) / len(ratios)) * 100


def calcular_urgencias(individuo: Individuo, motos: List[Motocicleta],
                       paquetes: List[Paquete], rutas: List[Dict] = None) -> float:
    """% de paquetes de urgencia alta entregados dentro de su ventana de tiempo."""
    rutas = rutas or simular_rutas(individuo, motos, paquetes)
    urgentes = {p.paquete_id for p in paquetes if p.urgencia == "alta"}
    if not urgentes:
        return 100.0
    cumplidos = sum(1 for r in rutas for par in r["paradas"]
                    if par["paquete_id"] in urgentes and par["cumple"])
    return (cumplidos / len(urgentes)) * 100


def calcular_combustible(individuo: Individuo, motos: List[Motocicleta],
                         paquetes: List[Paquete], rutas: List[Dict] = None) -> float:
    """Litros totales: suma de (distancia de cada ruta / rendimiento de su moto)."""
    rutas = rutas or simular_rutas(individuo, motos, paquetes)
    return sum(r["litros"] for r in rutas)


def calcular_balance(individuo: Individuo, paquetes: List[Paquete]) -> float:
    paquetes_por_id = {p.paquete_id: p for p in paquetes}
    combos = {(g.moto_id, g.viaje_id) for g in individuo.genes}
    if not combos:
        return 0.0
    desbalances = []
    for (moto_id, viaje_id) in combos:
        grupo = [g for g in individuo.genes if g.moto_id == moto_id and g.viaje_id == viaje_id]
        peso_frontal = sum(paquetes_por_id[g.paquete_id].peso_kg for g in grupo
                            if g.posicion.startswith("frontal"))
        peso_trasera = sum(paquetes_por_id[g.paquete_id].peso_kg for g in grupo
                            if g.posicion.startswith("trasera"))
        total = peso_frontal + peso_trasera
        if total > 0:
            desbalances.append(abs(peso_frontal - peso_trasera) / total)
    return (sum(desbalances) / len(desbalances)) * 100 if desbalances else 0.0


def calcular_violaciones_fragilidad(individuo: Individuo, paquetes: List[Paquete]) -> int:
    """Regla de fragilidad (base de conocimiento): un paquete frágil en posición
    baja no debe tener encima, en el mismo lado del compartimento, un paquete más
    pesado. Devuelve el número de violaciones de la regla."""
    paquetes_por_id = {p.paquete_id: p for p in paquetes}
    encima_de = {"frontal-baja": "frontal-alta", "trasera-baja": "trasera-alta"}
    violaciones = 0
    for g in individuo.genes:
        pkt = paquetes_por_id[g.paquete_id]
        if not pkt.fragil or g.posicion not in encima_de:
            continue
        for otro in individuo.genes:
            if (otro.moto_id == g.moto_id and otro.viaje_id == g.viaje_id
                    and otro.posicion == encima_de[g.posicion]
                    and paquetes_por_id[otro.paquete_id].peso_kg > pkt.peso_kg):
                violaciones += 1
                break
    return violaciones


# ---------------------------------------------------------------------------
# 4. Función de aptitud
# ---------------------------------------------------------------------------

PESOS_DEFECTO = {"w1": 0.4, "w2": 0.4, "w3": 0.1, "w4": 0.1, "w5": 2.0}


def funcion_aptitud(individuo: Individuo, motos: List[Motocicleta],
                     paquetes: List[Paquete], pesos: Dict[str, float] = None) -> float:
    pesos = pesos or PESOS_DEFECTO
    rutas = simular_rutas(individuo, motos, paquetes)
    aprovechamiento = calcular_aprovechamiento(individuo, motos, paquetes)
    urgencias = calcular_urgencias(individuo, motos, paquetes, rutas)
    combustible = calcular_combustible(individuo, motos, paquetes, rutas)
    balance = calcular_balance(individuo, paquetes)
    violaciones = calcular_violaciones_fragilidad(individuo, paquetes)

    aptitud = (pesos["w1"] * aprovechamiento
               + pesos["w2"] * urgencias
               - pesos["w3"] * combustible
               - pesos["w4"] * balance
               - pesos.get("w5", 0.0) * violaciones)

    individuo.aptitud = aptitud
    return aptitud


def evaluar_variables(individuo: Individuo, motos: List[Motocicleta],
                       paquetes: List[Paquete]) -> Dict[str, float]:
    rutas = simular_rutas(individuo, motos, paquetes)
    return {
        "Aprovechamiento": calcular_aprovechamiento(individuo, motos, paquetes),
        "Urgencias": calcular_urgencias(individuo, motos, paquetes, rutas),
        "Combustible": calcular_combustible(individuo, motos, paquetes, rutas),
        "Balance": calcular_balance(individuo, paquetes),
        "Violaciones": calcular_violaciones_fragilidad(individuo, paquetes),
    }


# ---------------------------------------------------------------------------
# 5. Selección (torneo), Cruza, Mutación, Poda
# ---------------------------------------------------------------------------

def seleccion_torneo(poblacion: List[Individuo], k: int = 3) -> Individuo:
    participantes = random.sample(poblacion, min(k, len(poblacion)))
    return max(participantes, key=lambda ind: ind.aptitud)


def generar_parejas(poblacion: List[Individuo]) -> List[Tuple[Individuo, Individuo]]:
    parejas = []
    for _ in range(len(poblacion) // 2):
        p1 = seleccion_torneo(poblacion)
        p2 = seleccion_torneo(poblacion)
        parejas.append((p1, p2))
    return parejas


def cruza(padre1: Individuo, padre2: Individuo, paquetes: List[Paquete],
          motos: List[Motocicleta]) -> Tuple[Individuo, Individuo]:
    """Cruza de un punto sobre la lista de genes (ordenada por paquete_id)."""
    n = len(padre1.genes)
    punto = random.randint(1, n - 1) if n > 1 else 1

    genes1 = sorted(padre1.genes, key=lambda g: g.paquete_id)
    genes2 = sorted(padre2.genes, key=lambda g: g.paquete_id)

    hijo1_genes = [Gen(g.paquete_id, g.moto_id, g.viaje_id, g.posicion, g.orden)
                   for g in (genes1[:punto] + genes2[punto:])]
    hijo2_genes = [Gen(g.paquete_id, g.moto_id, g.viaje_id, g.posicion, g.orden)
                   for g in (genes2[:punto] + genes1[punto:])]

    hijo1 = reparar_individuo(Individuo(genes=hijo1_genes), paquetes, motos)
    hijo2 = reparar_individuo(Individuo(genes=hijo2_genes), paquetes, motos)
    return hijo1, hijo2


def mutacion(individuo: Individuo, prob_mutacion: float, paquetes: List[Paquete],
             motos: List[Motocicleta]) -> Individuo:
    for gen in individuo.genes:
        r = random.random()
        if r < prob_mutacion:
            # Reasignación: otra moto, viaje y posición, y un lugar al azar en la ruta
            moto = random.choice(motos)
            gen.moto_id = moto.moto_id
            gen.viaje_id = random.randint(1, moto.viajes_max_por_dia)
            gen.posicion = random.choice(POSICIONES)
            gen.orden = random.uniform(0, len(individuo.genes))
        elif r < 2 * prob_mutacion:
            # Cambio de orden: mueve el paquete a otro lugar de su misma ruta
            gen.orden = random.uniform(0, len(individuo.genes))
    return reparar_individuo(individuo, paquetes, motos)


def poda(poblacion: List[Individuo], tam_maximo: int) -> List[Individuo]:
    ordenados = sorted(poblacion, key=lambda ind: ind.aptitud, reverse=True)
    return ordenados[:tam_maximo]


# ---------------------------------------------------------------------------
# 6. Ciclo principal del AG
# ---------------------------------------------------------------------------

def ejecutar_ag(paquetes: List[Paquete], motos: List[Motocicleta],
                 tam_poblacion: int = 40, generaciones: int = 60,
                 prob_cruza: float = 0.85, prob_mutacion: float = 0.05,
                 pesos: Dict[str, float] = None) -> Dict:

    poblacion = inicializar_poblacion(tam_poblacion, paquetes, motos)
    for ind in poblacion:
        funcion_aptitud(ind, motos, paquetes, pesos)

    historial_aptitud = {"mejor": [], "peor": [], "promedio": []}
    historial_variables = {"Aprovechamiento": [], "Urgencias": [], "Combustible": [], "Balance": [], "Violaciones": []}

    for gen_num in range(generaciones):
        parejas = generar_parejas(poblacion)
        descendencia = []
        for p1, p2 in parejas:
            if random.random() < prob_cruza:
                h1, h2 = cruza(p1, p2, paquetes, motos)
            else:
                h1, h2 = p1.copia(), p2.copia()
            h1 = mutacion(h1, prob_mutacion, paquetes, motos)
            h2 = mutacion(h2, prob_mutacion, paquetes, motos)
            funcion_aptitud(h1, motos, paquetes, pesos)
            funcion_aptitud(h2, motos, paquetes, pesos)
            descendencia.extend([h1, h2])

        poblacion_extendida = poblacion + descendencia
        poblacion = poda(poblacion_extendida, tam_poblacion)

        aptitudes = [ind.aptitud for ind in poblacion]
        historial_aptitud["mejor"].append(max(aptitudes))
        historial_aptitud["peor"].append(min(aptitudes))
        historial_aptitud["promedio"].append(sum(aptitudes) / len(aptitudes))

        mejor_ind = poblacion[0]
        vars_mejor = evaluar_variables(mejor_ind, motos, paquetes)
        for k, v in vars_mejor.items():
            historial_variables[k].append(v)

    poblacion_final = sorted(poblacion, key=lambda ind: ind.aptitud, reverse=True)
    return {
        "poblacion_final": poblacion_final,
        "mejores_3": poblacion_final[:3],
        "historial_aptitud": historial_aptitud,
        "historial_variables": historial_variables,
    }
