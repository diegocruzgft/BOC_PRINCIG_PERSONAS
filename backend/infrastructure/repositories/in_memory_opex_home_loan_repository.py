"""Doble de pruebas del OpexHomeLoanRepository: base simulada en memoria del sandbox local y de las pruebas.
Implementa los mismos metodos que opex_home_loan_repository.py (no es una capa nueva: es la misma clase de repositorio
con almacenamiento en memoria). Datos de apoyo FICTICIOS (iguales a los de db/sql/01_tablas_apoyo.sql).
`merge` llama al doble del SP (in_memory_sp_merge_viv_tasas_opex.py), que reproduce sus pasos, mensajes y contrato
ok/message, y luego escribe la auditoria app-side como el repositorio real. El reemplazo es atomico: la tabla solo se
intercambia si el SP devuelve ok."""
import threading
from dataclasses import replace
from datetime import datetime, timezone
from decimal import Decimal

from domain.entities.parameters_home_loan.opex_home_loan import OpexHomeLoan
from domain.entities.parameters_home_loan.opex_home_loan_audit import OpexHomeLoanAudit
from domain.entities.parameters_home_loan.sp_load_result import SpLoadResult
from domain.exceptions import RepositoryError
from infrastructure.repositories import in_memory_sp_merge_viv_tasas_opex as sp
from infrastructure.repositories.opex_home_loan_repository import OpexHomeLoanRepository

SEED_SEGMENTOS = ["SEG_FICTICIO_A", "SEG_FICTICIO_B", "SEG_FICTICIO_C"]
SEED_LINEAS = ["LINEA_FICTICIA_1", "LINEA_FICTICIA_2"]
SEED_PLAZOS = {"VIVIENDA": [60, 120, 180, 240]}   # TBL_PRODUCTOS + TBL_PRODUCTO_PLAZOS (NUM_PLAZO = '60;120;180;240')


def _now():
    return datetime.now(timezone.utc).replace(microsecond=0, tzinfo=None)  # UTC sin zona, como DATETIME2


class InMemoryOpexHomeLoanRepository(OpexHomeLoanRepository):
    def __init__(self, segmentos=None, lineas=None, plazos=None, clock=_now):
        self.segmentos = list(SEED_SEGMENTOS if segmentos is None else segmentos)
        self.lineas = list(SEED_LINEAS if lineas is None else lineas)
        self.productos = {k: ";".join(str(p) for p in v) for k, v in (SEED_PLAZOS if plazos is None else plazos).items()}
        self.clock = clock
        self._data, self._audit = [], []
        self._lock = threading.Lock()
        self.fail_on_replace = False  # solo para pruebas: simula una caida (conexion) durante el cargue

    def reset(self):
        with self._lock:
            self._data, self._audit = [], []

    def merge(self, items_json, truncate, user, file_name, processed_at):
        with self._lock:
            if self.fail_on_replace:
                raise RepositoryError("fallo simulado")  # antes de tocar _data: todo o nada
            previous = len(self._data)
            result, new = sp.run(items_json, truncate, productos=self.productos, segmentos=self.segmentos,
                                 lineas=self.lineas, table=self._data, now=processed_at)
            if result.ok:
                self._data = new
                self._audit.append(OpexHomeLoanAudit(fecha_hora=processed_at, usuario=user, resultado="EXITOSO",
                                                     nombre_archivo=file_name, registros_nuevos=result.insertados,
                                                     registros_anteriores=previous))
            else:
                self._audit.append(OpexHomeLoanAudit(fecha_hora=processed_at, usuario=user, resultado="RECHAZADO",
                                                     nombre_archivo=file_name, detalle=(result.message or "")[:2000]))
            result.registros_anteriores = previous
            result.fecha_hora = processed_at
            return result

    def log_rejection(self, user, file_name, detail):
        with self._lock:
            self._audit.append(OpexHomeLoanAudit(fecha_hora=self.clock(), usuario=user, resultado="RECHAZADO",
                                                 nombre_archivo=file_name, detalle=(detail or "")[:2000]))

    @staticmethod
    def _entity(t):
        return OpexHomeLoan(segmento=t["segmento"], linea=t["linea"], rango_plazo_inferior=t["plazo"], rango_monto_inferior=t["monto"],
                            opex_ea=(t["fraction"] * 100).quantize(Decimal("1e-4")), fecha_cargue=t["fecha"], usuario_cargue=t["usuario"])

    @staticmethod
    def _sort_key(r):
        return (r.segmento.casefold(), r.linea.casefold(), r.rango_plazo_inferior, r.rango_monto_inferior)

    def get_all(self, filters, page, page_size):
        with self._lock:
            rows = [self._entity(t) for t in self._data]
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
