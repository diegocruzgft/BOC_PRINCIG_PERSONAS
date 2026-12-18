"""Valores vigentes de los catalogos que valida el cargue (TBL_SEGMENTOS, TBL_VIV_LINEAS_CREDITO, TBL_VIV_PRODUCTO_PLAZOS y
los demas de apoyo). Los lee el repositorio; nunca listas fijas.
`plazos`: plazos del producto fijo (VIV_018, VIV_019). `extra`: los demas catalogos por nombre (destinos, tipos_tasa, clusters,
rangos_cluster, estados_garantia, productos) y 'plazos_por_producto' (producto -> plazos, para VIV_014)."""
from dataclasses import dataclass, field
from typing import Dict, List, Set


@dataclass
class HomeLoanCatalogs:
    segmentos: List[str]
    lineas: List[str]
    plazos: Set[int]
    extra: Dict[str, object] = field(default_factory=dict)

    def get(self, name):
        if name in ("segmentos", "lineas"):
            return getattr(self, name)
        return self.extra.get(name, [])
