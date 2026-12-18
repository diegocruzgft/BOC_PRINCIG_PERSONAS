"""Valores vigentes de los catalogos que valida el cargue (TBL_SEGMENTOS, TBL_VIV_LINEAS_CREDITO,
TBL_VIV_PRODUCTO_PLAZOS). Los lee el repositorio; nunca listas fijas."""
from dataclasses import dataclass
from typing import List, Set


@dataclass
class HomeLoanCatalogs:
    segmentos: List[str]
    lineas: List[str]
    plazos: Set[int]

