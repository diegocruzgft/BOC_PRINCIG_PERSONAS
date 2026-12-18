"""Doble de pruebas del OpexHomeLoanRepository: base simulada en memoria del sandbox local y de las pruebas.
Implementa los mismos metodos que opex_home_loan_repository.py (no es una capa nueva: es la misma clase de repositorio
con almacenamiento en memoria). Datos de apoyo FICTICIOS (iguales a los de db/sql/01_tablas_apoyo.sql).
El reemplazo es atomico: se arma la lista nueva y se intercambia de una vez."""
import threading
from dataclasses import replace
from datetime import datetime, timezone

from domain.entities.parameters_home_loan.home_loan_catalogs import HomeLoanCatalogs
from domain.entities.parameters_home_loan.opex_home_loan_audit import OpexHomeLoanAudit
from domain.exceptions import RepositoryError
from infrastructure.repositories.opex_home_loan_repository import OpexHomeLoanRepository

SEED_SEGMENTOS = ["SEG_FICTICIO_A", "SEG_FICTICIO_B", "SEG_FICTICIO_C"]
SEED_LINEAS = ["LINEA_FICTICIA_1", "LINEA_FICTICIA_2"]
SEED_PLAZOS = {"VIVIENDA": [60, 120, 180, 240]}


def _now():
    return datetime.now(timezone.utc).replace(microsecond=0, tzinfo=None)  # UTC sin zona, como DATETIME2


class InMemoryOpexHomeLoanRepository(OpexHomeLoanRepository):
    def __init__(self, segmentos=None, lineas=None, plazos=None, clock=_now):
        self.segmentos = list(SEED_SEGMENTOS if segmentos is None else segmentos)
        self.lineas = list(SEED_LINEAS if lineas is None else lineas)
        self.plazos = {k: list(v) for k, v in (SEED_PLAZOS if plazos is None else plazos).items()}
        self.clock = clock
        self._data, self._audit = [], []
        self._lock = threading.Lock()
        self.fail_on_replace = False  # solo para pruebas: simula una caida a mitad del cargue

    def reset(self):
        with self._lock:
            self._data, self._audit = [], []

    def get_catalogs(self, producto):
        return HomeLoanCatalogs(list(self.segmentos), list(self.lineas), set(self.plazos.get(producto, [])))

    def replace_all(self, records, user, file_name):
        with self._lock:
            now = self.clock()
            new = [replace(r, fecha_cargue=now, usuario_cargue=user) for r in records]
            if self.fail_on_replace:
                raise RepositoryError("fallo simulado")  # antes de tocar _data: todo o nada
            replaced = len(self._data)
            self._data = new
            audit = OpexHomeLoanAudit(fecha_hora=now, usuario=user, resultado="EXITOSO", nombre_archivo=file_name,
                                      registros_nuevos=len(new), registros_anteriores=replaced)
            self._audit.append(audit)
            return audit

    def log_rejection(self, user, file_name, detail):
        with self._lock:
            self._audit.append(OpexHomeLoanAudit(fecha_hora=self.clock(), usuario=user, resultado="RECHAZADO",
                                                 nombre_archivo=file_name, detalle=(detail or "")[:2000]))

    @staticmethod
    def _sort_key(r):
        return (r.segmento.casefold(), r.linea.casefold(), r.rango_plazo_inferior, r.rango_monto_inferior)

    def get_all(self, filters, page, page_size):
        with self._lock:
            rows = list(self._data)
        for f in ("segmento", "linea"):
            if filters.get(f):
                rows = [r for r in rows if filters[f].casefold() in getattr(r, f).casefold()]
        for f in ("rango_plazo_inferior", "rango_monto_inferior"):
            if filters.get(f) is not None:
                rows = [r for r in rows if getattr(r, f) == filters[f]]
        rows.sort(key=self._sort_key)
        start = (page - 1) * page_size
        return [replace(r) for r in rows[start:start + page_size]], len(rows)

    def get_last_load(self):
        with self._lock:
            ok = [a for a in self._audit if a.resultado == "EXITOSO"]
            return OpexHomeLoanAudit(usuario=ok[-1].usuario, fecha_hora=ok[-1].fecha_hora, resultado="EXITOSO") if ok else None

    def get_audit(self, page, page_size):
        with self._lock:
            rows = [replace(a, id=i + 1) for i, a in enumerate(self._audit)][::-1]
        start = (page - 1) * page_size
        return rows[start:start + page_size], len(rows)
