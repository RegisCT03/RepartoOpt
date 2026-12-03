"""
models.py
Clases del dominio: Paquete, Motocicleta, Gen e Individuo.
"""

from dataclasses import dataclass, field
from typing import List


URGENCIA_PESO = {"alta": 3, "media": 2, "baja": 1}


def hora_a_min(hora: str) -> int:
    """'08:30' -> 510 (minutos desde las 00:00)."""
    hh, mm = hora.split(":")
    return int(hh) * 60 + int(mm)


def min_a_hora(minutos: float) -> str:
    """510 -> '08:30'."""
    m = int(round(minutos))
    return f"{m // 60:02d}:{m % 60:02d}"


@dataclass
class Paquete:
    paquete_id: int
    peso_kg: float
    volumen_m3: float
    urgencia: str          # "alta" | "media" | "baja"
    fragil: bool
    zona_entrega: str
    tipo: str = "General"   # tipo del catálogo tipos_paquete.json
    ventana_inicio: str = "08:00"   # hora más temprana de entrega (HH:MM)
    ventana_fin: str = "18:00"      # hora límite de entrega (HH:MM)

    @property
    def ventana_inicio_min(self) -> int:
        return hora_a_min(self.ventana_inicio)

    @property
    def ventana_fin_min(self) -> int:
        return hora_a_min(self.ventana_fin)

    @property
    def peso_urgencia(self) -> int:
        return URGENCIA_PESO.get(self.urgencia, 1)


@dataclass
class Motocicleta:
    moto_id: str
    capacidad_peso_kg: float
    capacidad_volumen_m3: float
    consumo_km_por_litro: float
    viajes_max_por_dia: int = 2


@dataclass
class Gen:
    """Representa la asignación de UN paquete dentro del individuo."""
    paquete_id: int
    moto_id: str
    viaje_id: int
    posicion: str      # "frontal-baja", "frontal-alta", "trasera-baja", "trasera-alta"
    orden: int          # orden de entrega dentro de esa moto/viaje


@dataclass
class Individuo:
    """Un individuo es una lista de genes, uno por cada paquete."""
    genes: List[Gen] = field(default_factory=list)
    aptitud: float = None

    def gen_de(self, paquete_id: int) -> Gen:
        for g in self.genes:
            if g.paquete_id == paquete_id:
                return g
        raise ValueError(f"Paquete {paquete_id} no encontrado en el individuo")

    def genes_por_moto_viaje(self, moto_id: str, viaje_id: int) -> List[Gen]:
        return [g for g in self.genes
                if g.moto_id == moto_id and g.viaje_id == viaje_id]

    def copia(self) -> "Individuo":
        nuevos_genes = [Gen(g.paquete_id, g.moto_id, g.viaje_id, g.posicion, g.orden)
                         for g in self.genes]
        return Individuo(genes=nuevos_genes)
