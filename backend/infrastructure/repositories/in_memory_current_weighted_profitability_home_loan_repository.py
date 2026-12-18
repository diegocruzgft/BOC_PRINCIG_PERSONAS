"""Doble de pruebas del CurrentWeightedProfitabilityHomeLoanRepository: base simulada en memoria del sandbox local y de las
pruebas (misma clase de repositorio con almacenamiento en memoria; no es una capa nueva). Datos de apoyo FICTICIOS (iguales
a db/sql/20_tablas_apoyo_cluster.sql y 01_tablas_apoyo.sql).
`merge` llama al doble del SP (in_memory_sp_merge_viv_tasas_rntb_pnd_ct.py), que reproduce sus pasos, mensajes y contrato
ok/message, y luego escribe la auditoria app-side como el repositorio real. El reemplazo es atomico: la tabla solo se
intercambia si el SP devuelve ok."""
import threading
from dataclasses import replace
from decimal import Decimal

from domain.entities.parameters_home_loan.current_weighted_profitability_home_loan import CurrentWeightedProfitabilityHomeLoan
from domain.entities.parameters_home_loan.current_weighted_profitability_home_loan_audit import CurrentWeightedProfitabilityHomeLoanAudit
from domain.exceptions import RepositoryError
from infrastructure.repositories import in_memory_sp_merge_viv_tasas_rntb_pnd_ct as sp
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

    def merge(self, items_json, truncate, user, file_name, processed_at):
        with self._lock:
            if self.fail_on_replace:
                raise RepositoryError("fallo simulado")  # antes de tocar _data: todo o nada
            previous = len(self._data)
            result, new = sp.run(items_json, truncate, segmentos=self.segmentos, lineas=self.lineas, clusters=self.clusters,
                                 rangos_cluster=self.rangos_cluster, table=self._data, now=processed_at)
            if result.ok:
                self._data = new
                self._audit.append(CurrentWeightedProfitabilityHomeLoanAudit(
                    fecha_hora=processed_at, usuario=user, resultado="EXITOSO", nombre_archivo=file_name,
                    registros_nuevos=result.insertados, registros_anteriores=previous))
            else:
                self._audit.append(CurrentWeightedProfitabilityHomeLoanAudit(
                    fecha_hora=processed_at, usuario=user, resultado="RECHAZADO", nombre_archivo=file_name,
                    detalle=(result.message or "")[:2000]))
            result.registros_anteriores = previous
            result.fecha_hora = processed_at
            return result

    def log_rejection(self, user, file_name, detail):
        with self._lock:
            self._audit.append(CurrentWeightedProfitabilityHomeLoanAudit(
                fecha_hora=self.clock(), usuario=user, resultado="RECHAZADO", nombre_archivo=file_name,
                detalle=(detail or "")[:2000]))

    @staticmethod
    def _entity(t):
        pct = lambda f: (f * 100).quantize(Decimal("1e-4"))  # noqa: E731  (la vista devuelve puntos porcentuales)
        return CurrentWeightedProfitabilityHomeLoan(
            segmento=t["segmento"], linea=t["linea"], rango_inferior=pct(t["rango"]), cluster=t["cluster"],
            rango_cluster=t["rango_cluster"], piso=pct(t["piso"]), techo=pct(t["techo"]), pond_actual=pct(t["pond_actual"]),
            pond_nuevo=pct(t["pond_nuevo"]), fecha_cargue=t["fecha"], usuario_cargue=t["usuario"])

    @staticmethod
    def _sort_key(r):  # CA4: Segmento y Linea alfabetico; Rango_inferior numerico. Clúster y Rango_cluster: desempate propio
        return (r.segmento.casefold(), r.linea.casefold(), r.rango_inferior, r.cluster.casefold(), r.rango_cluster.casefold())

    def get_all(self, filters, page, page_size):
        with self._lock:
            rows = [self._entity(t) for t in self._data]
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
