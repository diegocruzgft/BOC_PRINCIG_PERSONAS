"""Doble de pruebas del CurrentWeightedProfitabilityHomeLoanRepository: base simulada en memoria del sandbox local y de las
pruebas (misma clase de repositorio con almacenamiento en memoria; no es una capa nueva). Datos de apoyo FICTICIOS (iguales
a db/sql/20_tablas_apoyo_cluster.sql y 01_tablas_apoyo.sql). Reemplazo atomico."""
import threading
from dataclasses import replace

from domain.entities.parameters_home_loan.current_weighted_profitability_home_loan_audit import CurrentWeightedProfitabilityHomeLoanAudit
from domain.entities.parameters_home_loan.home_loan_catalogs import CurrentWeightedProfitabilityCatalogs
from domain.exceptions import RepositoryError
from infrastructure.repositories.current_weighted_profitability_home_loan_repository import CurrentWeightedProfitabilityHomeLoanRepository
from infrastructure.repositories.in_memory_opex_home_loan_repository import SEED_LINEAS, SEED_SEGMENTOS, _now

SEED_CLUSTERS = ["CLUSTER_FICTICIO_1", "CLUSTER_FICTICIO_2"]
SEED_RANGOS_CLUSTER = ["RANGO_CLUSTER_FICTICIO_A", "RANGO_CLUSTER_FICTICIO_B"]


class InMemoryCurrentWeightedProfitabilityHomeLoanRepository(CurrentWeightedProfitabilityHomeLoanRepository):
    def __init__(self, segmentos=None, lineas=None, clusters=None, rangos_cluster=None, clock=_now):
        self.segmentos = list(SEED_SEGMENTOS if segmentos is None else segmentos)
        self.lineas = list(SEED_LINEAS if lineas is None else lineas)
        self.clusters = list(SEED_CLUSTERS if clusters is None else clusters)
        self.rangos_cluster = list(SEED_RANGOS_CLUSTER if rangos_cluster is None else rangos_cluster)
        self.clock = clock
        self._data, self._audit = [], []
        self._lock = threading.Lock()
        self.fail_on_replace = False  # solo para pruebas: simula una caida a mitad del cargue

    def reset(self):
        with self._lock:
            self._data, self._audit = [], []

    def get_catalogs(self):
        return CurrentWeightedProfitabilityCatalogs(list(self.segmentos), list(self.lineas), list(self.clusters),
                                                    list(self.rangos_cluster))

    def replace_all(self, records, user, file_name):
        with self._lock:
            now = self.clock()
            new = [replace(r, fecha_cargue=now, usuario_cargue=user) for r in records]
            if self.fail_on_replace:
                raise RepositoryError("fallo simulado")  # antes de tocar _data: todo o nada
            replaced = len(self._data)
            self._data = new
            audit = CurrentWeightedProfitabilityHomeLoanAudit(fecha_hora=now, usuario=user, resultado="EXITOSO",
                                                              nombre_archivo=file_name, registros_nuevos=len(new),
                                                              registros_anteriores=replaced)
            self._audit.append(audit)
            return audit

    def log_rejection(self, user, file_name, detail):
        with self._lock:
            self._audit.append(CurrentWeightedProfitabilityHomeLoanAudit(
                fecha_hora=self.clock(), usuario=user, resultado="RECHAZADO", nombre_archivo=file_name,
                detalle=(detail or "")[:2000]))

    @staticmethod
    def _sort_key(r):  # CA4: Segmento y Linea alfabetico; Rango_inferior numerico. Clúster y Rango_cluster: desempate propio
        return (r.segmento.casefold(), r.linea.casefold(), r.rango_inferior, r.cluster.casefold(), r.rango_cluster.casefold())

    def get_all(self, filters, page, page_size):
        with self._lock:
            rows = list(self._data)
        for f in ("segmento", "linea", "cluster", "rango_cluster"):
            if filters.get(f):
                rows = [r for r in rows if filters[f].casefold() in getattr(r, f).casefold()]
        rows.sort(key=self._sort_key)
        start = (page - 1) * page_size
        return [replace(r) for r in rows[start:start + page_size]], len(rows)

    def get_last_load(self):
        with self._lock:
            ok = [a for a in self._audit if a.resultado == "EXITOSO"]
            return (CurrentWeightedProfitabilityHomeLoanAudit(usuario=ok[-1].usuario, fecha_hora=ok[-1].fecha_hora,
                                                              resultado="EXITOSO") if ok else None)

    def get_audit(self, page, page_size):
        with self._lock:
            rows = [replace(a, id=i + 1) for i, a in enumerate(self._audit)][::-1]
        start = (page - 1) * page_size
        return rows[start:start + page_size], len(rows)
