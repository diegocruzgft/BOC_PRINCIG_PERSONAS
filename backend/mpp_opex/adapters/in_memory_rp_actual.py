"""Adaptador en memoria de RP Actual Vivienda. Reutiliza del piloto el reemplazo atomico, la auditoria y el ultimo cargue
(son genericos); cambia catalogos, orden y filtros. Datos de apoyo FICTICIOS (iguales a db/sql/20_tablas_apoyo_cluster.sql)."""
from ..rp_actual_domain import RpCatalogs
from ..rp_actual_ports import RpActualRepository
from .in_memory import InMemoryOpexViviendaRepository

SEED_CLUSTERS = ["CLUSTER_FICTICIO_1", "CLUSTER_FICTICIO_2"]
SEED_RANGOS_CLUSTER = ["RANGO_CLUSTER_FICTICIO_A", "RANGO_CLUSTER_FICTICIO_B"]


class InMemoryRpActualRepository(InMemoryOpexViviendaRepository, RpActualRepository):
    def __init__(self, clusters=None, rangos_cluster=None, **kw):
        super().__init__(**kw)
        self.clusters = list(SEED_CLUSTERS if clusters is None else clusters)
        self.rangos_cluster = list(SEED_RANGOS_CLUSTER if rangos_cluster is None else rangos_cluster)

    def get_catalogs(self, producto):
        return RpCatalogs(list(self.segmentos), list(self.lineas), list(self.clusters), list(self.rangos_cluster))

    @staticmethod
    def _sort_key(r):  # CA4: Segmento y Linea alfabetico; Rango_inferior numerico. Clúster y Rango_cluster: desempate propio
        return (r["segmento"].casefold(), r["linea"].casefold(), r["rango_inferior"], r["cluster"].casefold(),
                r["rango_cluster"].casefold())

    def query(self, filters, page, page_size):
        with self._lock:
            rows = list(self._data)
        for f in ("segmento", "linea", "cluster", "rango_cluster"):
            if filters.get(f):
                rows = [r for r in rows if filters[f].casefold() in r[f].casefold()]
        rows.sort(key=self._sort_key)
        start = (page - 1) * page_size
        return [dict(r) for r in rows[start:start + page_size]], len(rows)
