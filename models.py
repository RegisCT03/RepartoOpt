
from dataclasses import dataclass, field
from typing import List


URGENCIA_PESO = {"alta": 3, "media": 2, "baja": 1}


def hora_a_min(hora: str) -> int:
    hh, mm = hora.split(":")
    return int(hh) * 60 + int(mm)


def min_a_hora(minutos: float) -> str:
    m = int(round(minutos))
    return f"{m // 60:02d}:{m % 60:02d}"


@dataclass
class Paquete:
    paquete_id: int
    peso_kg: float
    volumen_m3: float
    urgencia: str
    fragil: bool
    zona_entrega: str
    tipo: str = "General"
    ventana_inicio: str = "08:00"
    ventana_fin: str = "18:00"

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
    paquete_id: int
    moto_id: str
    viaje_id: int
    posicion: str
    orden: int


@dataclass
class Individuo:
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
