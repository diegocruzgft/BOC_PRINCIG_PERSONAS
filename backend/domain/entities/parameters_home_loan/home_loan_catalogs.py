"""Valores vigentes de los catalogos que valida el cargue (TBL_SEGMENTOS, TBL_VIV_LINEAS_CREDITO,
TBL_VIV_PRODUCTO_PLAZOS). Los lee el repositorio; nunca listas fijas."""
from dataclasses import dataclass
from typing import List, Set


@dataclass
class HomeLoanCatalogs:
    segmentos: List[str]
    lineas: List[str]
    plazos: Set[int]


@dataclass
class CurrentWeightedProfitabilityCatalogs:
    """Catalogos de RP Actual Vivienda: TBL_SEGMENTOS, TBL_VIV_LINEAS_CREDITO, TBL_CLUSTERS, TBL_RANGOS_CLUSTER
    (reales: TO_094, VIV_002, TO_098, TO_099). Los lee el repositorio; nunca listas fijas."""
    segmentos: List[str]
    lineas: List[str]
    clusters: List[str]
    rangos_cluster: List[str]
