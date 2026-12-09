import random
from collections import defaultdict
from typing import List, Dict, Tuple

from models import Paquete, Motocicleta, Gen, Individuo
from utils import POSICIONES
from rutas import simular_rutas

EPS = 1e-9

def _slots(motos: List[Motocicleta]) -> List[Tuple[str, int]]:
    return [(m.moto_id, v) for m in motos for v in range(1, m.viajes_max_por_dia + 1)]


def _peso_volumen_grupo(genes_grupo, paquetes_por_id):
    peso = sum(paquetes_por_id[g.paquete_id].peso_kg for g in genes_grupo)
    volumen = sum(paquetes_por_id[g.paquete_id].volumen_m3 for g in genes_grupo)
    return peso, volumen

FIRMA_MODO = "asignacion"

def _firma(individuo: Individuo) -> tuple:
    if FIRMA_MODO == "asignacion":
        return tuple(sorted((g.paquete_id, g.moto_id, g.viaje_id) for g in individuo.genes))
    if FIRMA_MODO == "ruta":
        return tuple(sorted((g.paquete_id, g.moto_id, g.viaje_id, g.orden) for g in individuo.genes))
    return tuple(sorted((g.paquete_id, g.moto_id, g.viaje_id, g.posicion, g.orden)
                        for g in individuo.genes))

def _viaje_sesgado(moto: Motocicleta) -> int:
    viajes = list(range(1, moto.viajes_max_por_dia + 1))
    return random.choices(viajes, weights=[0.5 ** (v - 1) for v in viajes])[0]


def generar_individuo(paquetes: List[Paquete], motos: List[Motocicleta],
                      heuristico: bool = False) -> Individuo:
    genes = []
    for p in paquetes:
        moto = random.choice(motos)
        viaje = _viaje_sesgado(moto)
        posicion = random.choice(POSICIONES)
        if heuristico:
            orden = p.ventana_fin_min + random.uniform(0, 90)
        else:
            orden = random.random()
        genes.append(Gen(p.paquete_id, moto.moto_id, viaje, posicion, orden=orden))
    return reparar_individuo(Individuo(genes=genes), paquetes, motos)


def inicializar_poblacion(tam_poblacion: int, paquetes: List[Paquete],
                          motos: List[Motocicleta]) -> List[Individuo]:
    return [generar_individuo(paquetes, motos, heuristico=(i % 2 == 0))
            for i in range(tam_poblacion)]

def reparar_individuo(individuo: Individuo, paquetes: List[Paquete],
                      motos: List[Motocicleta]) -> Individuo:
    pp = {p.paquete_id: p for p in paquetes}
    mm = {m.moto_id: m for m in motos}
    slots = _slots(motos)
    carga = defaultdict(lambda: [0.0, 0.0])
    miembros = defaultdict(list)
    for g in individuo.genes:
        k = (g.moto_id, g.viaje_id)
        carga[k][0] += pp[g.paquete_id].peso_kg
        carga[k][1] += pp[g.paquete_id].volumen_m3
        miembros[k].append(g)

    def excede(k):
        m = mm[k[0]]
        return carga[k][0] > m.capacidad_peso_kg + EPS or carga[k][1] > m.capacidad_volumen_m3 + EPS

    def cabe(k, p):
        m = mm[k[0]]
        return (carga[k][0] + p.peso_kg <= m.capacidad_peso_kg + EPS and
                carga[k][1] + p.volumen_m3 <= m.capacidad_volumen_m3 + EPS)

    for k in list(miembros):
        while excede(k) and miembros[k]:
            g = min(miembros[k], key=lambda x: (pp[x.paquete_id].peso_urgencia,
                                                -pp[x.paquete_id].peso_kg))
            p = pp[g.paquete_id]
            destinos = [s for s in slots if s != k and cabe(s, p)]
            if not destinos:
                break
            random.shuffle(destinos)
            destinos.sort(key=lambda s: s[1])
            d = destinos[0]
            miembros[k].remove(g)
            carga[k][0] -= p.peso_kg
            carga[k][1] -= p.volumen_m3
            g.moto_id, g.viaje_id = d
            miembros[d].append(g)
            carga[d][0] += p.peso_kg
            carga[d][1] += p.volumen_m3

    _normalizar_orden(individuo)
    return individuo


def _normalizar_orden(individuo: Individuo):
    grupos = defaultdict(list)
    for g in individuo.genes:
        grupos[(g.moto_id, g.viaje_id)].append(g)
    for grupo in grupos.values():
        grupo.sort(key=lambda g: (g.orden, g.paquete_id))
        for i, g in enumerate(grupo, start=1):
            g.orden = i

def calcular_aprovechamiento(individuo: Individuo, motos: List[Motocicleta], paquetes: List[Paquete]) -> float:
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
        ratios.append((peso / moto.capacidad_peso_kg + volumen / moto.capacidad_volumen_m3) / 2)
    return (sum(ratios) / len(ratios)) * 100


def calcular_urgencias(individuo: Individuo, motos: List[Motocicleta],
                       paquetes: List[Paquete], rutas: List[Dict] = None) -> float:
    if rutas is None:
        rutas = simular_rutas(individuo, motos, paquetes)
    urgentes = {p.paquete_id for p in paquetes if p.urgencia == "alta"}
    if not urgentes:
        return 100.0
    cumplidos = sum(1 for r in rutas for par in r["paradas"]
                    if par["paquete_id"] in urgentes and par["cumple"])
    return (cumplidos / len(urgentes)) * 100


def calcular_combustible(individuo: Individuo, motos: List[Motocicleta],
                         paquetes: List[Paquete], rutas: List[Dict] = None) -> float:
    if rutas is None:
        rutas = simular_rutas(individuo, motos, paquetes)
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


def calcular_exceso_capacidad(individuo: Individuo, motos: List[Motocicleta],
                              paquetes: List[Paquete]) -> float:
    paquetes_por_id = {p.paquete_id: p for p in paquetes}
    motos_por_id = {m.moto_id: m for m in motos}
    grupos = defaultdict(list)
    for g in individuo.genes:
        grupos[(g.moto_id, g.viaje_id)].append(g)
    exceso = 0.0
    for (moto_id, _), grupo in grupos.items():
        peso, vol = _peso_volumen_grupo(grupo, paquetes_por_id)
        m = motos_por_id[moto_id]
        exceso += max(0.0, peso / m.capacidad_peso_kg - 1) + max(0.0, vol / m.capacidad_volumen_m3 - 1)
    return exceso


PESOS_DEFECTO = {"w1": 1.0, "w2": 1.0, "w3": 1.0, "w4": 1.0, "w5": 1.0, "w6": 5.0}


def funcion_aptitud(individuo: Individuo, motos: List[Motocicleta], paquetes: List[Paquete], pesos: Dict[str, float] = None) -> float:
    w = {**PESOS_DEFECTO, **(pesos or {})}
    rutas = simular_rutas(individuo, motos, paquetes)
    aprovechamiento = calcular_aprovechamiento(individuo, motos, paquetes)
    urgencias = calcular_urgencias(individuo, motos, paquetes, rutas)
    combustible = calcular_combustible(individuo, motos, paquetes, rutas)
    balance = calcular_balance(individuo, paquetes)
    violaciones = calcular_violaciones_fragilidad(individuo, paquetes)
    exceso = calcular_exceso_capacidad(individuo, motos, paquetes)

    #O1 aprovechamiento
    #O2 urgencias
    #O3 combustible
    #O4 balance
    #O5 fragilidad
    #O6 exceso de capacidad
    o1 = max(aprovechamiento / 100.0, 1e-3)
    o2 = max(urgencias / 100.0, 0.05)
    o3, o4, o5, o6 = combustible, balance / 100.0, violaciones, exceso

    aptitud = (o1 ** w["w1"] * o2 ** w["w2"]
               * (1.0 / (1.0 + o3)) ** w["w3"]
               * (1.0 / (1.0 + o4)) ** w["w4"]
               * (1.0 / (1.0 + o5)) ** w["w5"]
               * (1.0 / (1.0 + o6)) ** w["w6"])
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


def es_valido(individuo: Individuo, motos: List[Motocicleta], paquetes: List[Paquete]) -> bool:
    """Todos los paquetes asignados una sola vez y ninguna moto/viaje excede su capacidad."""
    ids = sorted(g.paquete_id for g in individuo.genes)
    return ids == sorted(p.paquete_id for p in paquetes) and \
        calcular_exceso_capacidad(individuo, motos, paquetes) <= EPS


def seleccion_torneo(poblacion: List[Individuo], k: int = 3) -> Individuo:
    participantes = random.sample(poblacion, min(k, len(poblacion)))
    return max(participantes, key=lambda ind: ind.aptitud)


def generar_parejas(poblacion: List[Individuo]) -> List[Tuple[Individuo, Individuo]]:
    return [(seleccion_torneo(poblacion), seleccion_torneo(poblacion))
            for _ in range(max(1, len(poblacion) // 2))]


def cruza(padre1: Individuo, padre2: Individuo, paquetes: List[Paquete],
          motos: List[Motocicleta]) -> Tuple[Individuo, Individuo]:
    g1 = {g.paquete_id: g for g in padre1.genes}
    g2 = {g.paquete_id: g for g in padre2.genes}
    grupos = sorted({(g.moto_id, g.viaje_id) for g in padre1.genes})
    elegidos = {k for k in grupos if random.random() < 0.5}
    if not elegidos:
        elegidos = {random.choice(grupos)}

    def hijo(a, b):
        genes = []
        for pid, ga_ in a.items():
            origen = ga_ if (ga_.moto_id, ga_.viaje_id) in elegidos else b[pid]
            genes.append(Gen(pid, origen.moto_id, origen.viaje_id, origen.posicion, origen.orden))
        return reparar_individuo(Individuo(genes=genes), paquetes, motos)

    return hijo(g1, g2), hijo(g2, g1)

def _mov_mover(g, individuo, motos):
    usados = list({(x.moto_id, x.viaje_id) for x in individuo.genes} - {(g.moto_id, g.viaje_id)})
    if usados and random.random() < 0.8:
        destino = random.choice(usados)
    else:
        destino = random.choice(_slots(motos))
    g.moto_id, g.viaje_id = destino
    g.posicion = random.choice(POSICIONES)
    g.orden = random.uniform(0, len(individuo.genes))


def _mov_intercambiar(g, individuo, motos):
    otro = random.choice(individuo.genes)
    for campo in ("moto_id", "viaje_id", "posicion", "orden"):
        a, b = getattr(g, campo), getattr(otro, campo)
        setattr(g, campo, b)
        setattr(otro, campo, a)


def _mov_posicion(g, individuo, motos):
    g.posicion = random.choice([p for p in POSICIONES if p != g.posicion])


def _mov_orden(g, individuo, motos):
    mismos = [x for x in individuo.genes
              if x.moto_id == g.moto_id and x.viaje_id == g.viaje_id and x is not g]
    if mismos:
        otro = random.choice(mismos)
        g.orden, otro.orden = otro.orden, g.orden


_MOVIMIENTOS = [(_mov_mover, 0.35), (_mov_intercambiar, 0.20), (_mov_posicion, 0.20), (_mov_orden, 0.25)]


def mutacion(individuo: Individuo, prob_mut_gen: float, paquetes: List[Paquete],
             motos: List[Motocicleta]) -> Individuo:
    mutado = False
    funcs = [m for m, _ in _MOVIMIENTOS]
    probs = [p for _, p in _MOVIMIENTOS]
    for gen in list(individuo.genes):
        if random.random() < prob_mut_gen:
            mutado = True
            random.choices(funcs, weights=probs)[0](gen, individuo, motos)
    if mutado:
        return reparar_individuo(individuo, paquetes, motos)
    return individuo


def poda(poblacion: List[Individuo], tam_maximo: int) -> List[Individuo]:
    ordenados = sorted(poblacion, key=lambda ind: ind.aptitud, reverse=True)
    vistos, unicos, repetidos = set(), [], []
    for ind in ordenados:
        f = _firma(ind)
        (repetidos if f in vistos else unicos).append(ind)
        vistos.add(f)
    return (unicos + repetidos)[:tam_maximo]


def ejecutar_ag(paquetes: List[Paquete], motos: List[Motocicleta],
                tam_poblacion: int = 40, generaciones: int = 60,
                prob_cruza: float = 0.70, prob_mut_ind: float = 0.30,
                prob_mut_gen: float = 0.25,
                pesos: Dict[str, float] = None,
                paciencia: int = None, frac_inmigrantes: float = 0.5) -> Dict:
    if paciencia is None:
        paciencia = 5 if tam_poblacion <= 20 else 0

    poblacion = inicializar_poblacion(tam_poblacion, paquetes, motos)
    for ind in poblacion:
        funcion_aptitud(ind, motos, paquetes, pesos)

    historial_aptitud = {"mejor": [], "peor": [], "promedio": []}
    historial_variables = {"Aprovechamiento": [], "Urgencias": [], "Combustible": [],
                           "Balance": [], "Violaciones": []}
    mejores_por_generacion = []
    mejor_previo, sin_mejora = float("-inf"), 0

    for _ in range(generaciones):
        descendencia = []
        for p1, p2 in generar_parejas(poblacion):
            if random.random() < prob_cruza:
                h1, h2 = cruza(p1, p2, paquetes, motos)
            else:
                h1, h2 = p1.copia(), p2.copia()
            if random.random() < prob_mut_ind:
                h1 = mutacion(h1, prob_mut_gen, paquetes, motos)
            if random.random() < prob_mut_ind:
                h2 = mutacion(h2, prob_mut_gen, paquetes, motos)
            funcion_aptitud(h1, motos, paquetes, pesos)
            funcion_aptitud(h2, motos, paquetes, pesos)
            descendencia.extend([h1, h2])

        poblacion = poda(poblacion + descendencia, tam_poblacion)
        mejor = poblacion[0].aptitud
        sin_mejora = 0 if mejor > mejor_previo + 1e-12 else sin_mejora + 1
        mejor_previo = max(mejor, mejor_previo)
        if paciencia and sin_mejora >= paciencia and tam_poblacion >= 4:
            n_inm = max(1, int(frac_inmigrantes * tam_poblacion))
            nuevos = [generar_individuo(paquetes, motos, heuristico=(i % 2 == 0))
                      for i in range(n_inm)]
            for ind in nuevos:
                funcion_aptitud(ind, motos, paquetes, pesos)
            poblacion = poblacion[:tam_poblacion - n_inm] + nuevos
            poblacion.sort(key=lambda ind: ind.aptitud, reverse=True)
            sin_mejora = 0

        aptitudes = [ind.aptitud for ind in poblacion]
        historial_aptitud["mejor"].append(max(aptitudes))
        historial_aptitud["peor"].append(min(aptitudes))
        historial_aptitud["promedio"].append(sum(aptitudes) / len(aptitudes))

        mejor_ind = max(poblacion, key=lambda ind: ind.aptitud)
        mejores_por_generacion.append(mejor_ind.copia())
        mejores_por_generacion[-1].aptitud = mejor_ind.aptitud
        for k, v in evaluar_variables(mejor_ind, motos, paquetes).items():
            historial_variables[k].append(v)

    poblacion_final = sorted(poblacion, key=lambda ind: ind.aptitud, reverse=True)
    return {
        "poblacion_final": poblacion_final,
        "mejores_3": poblacion_final[:3],
        "historial_aptitud": historial_aptitud,
        "historial_variables": historial_variables,
        "mejores_por_generacion": mejores_por_generacion,
    }