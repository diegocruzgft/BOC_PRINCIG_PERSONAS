"""Doble de pruebas del OpexHomeLoanRepository: base simulada en memoria del sandbox local y de las pruebas.
Es la misma clase de repositorio (hereda bulk_upsert y get_columns_excel de VivOpexRepository) con un `db` en memoria en lugar
de SQL Server: InMemoryDb.execute_sp llama al doble del SP (in_memory_sp_merge_viv_tasas_opex.py), que reproduce sus pasos,
mensajes y contrato ok/message; InMemoryDb.fetch_all responde la consulta de ADMMPP.TBL_CONF_GRID. Datos de apoyo FICTICIOS
(iguales a los de db/sql/01_tablas_apoyo.sql y db/sql/06_tbl_conf_grid_viv_opex.sql). El reemplazo es atomico: la tabla solo se
intercambia si el SP devuelve ok."""
import json
import threading
from dataclasses import replace
from datetime import datetime, timezone
from decimal import Decimal

import config
from domain.entities.parameters_home_loan.opex_home_loan import OpexHomeLoan
from domain.entities.parameters_home_loan.opex_home_loan_audit import OpexHomeLoanAudit
from domain.exceptions import RepositoryError
from infrastructure.repositories import in_memory_sp_merge_viv_tasas_opex as sp
from infrastructure.repositories.opex_home_loan_repository import OpexHomeLoanRepository

SEED_SEGMENTOS = ["SEG_FICTICIO_A", "SEG_FICTICIO_B", "SEG_FICTICIO_C"]
SEED_LINEAS = ["LINEA_FICTICIA_1", "LINEA_FICTICIA_2"]
SEED_PLAZOS = {"VIVIENDA": [60, 120, 180, 240]}   # TBL_PRODUCTOS + TBL_PRODUCTO_PLAZOS (NUM_PLAZO = '60;120;180;240')
SEED_GRID = {"viv_opex": config.CONFIG_JSON_OPEX_VIVIENDA["VALID_COLUMNS"]}   # TBL_CONF_GRID (STR_ID -> COLUMNS_EXCEL)


def _now():
    return datetime.now(timezone.utc).replace(microsecond=0, tzinfo=None)  # UTC sin zona, como DATETIME2


class InMemoryDb:
    """Doble de SqlServerDb: solo responde la consulta de TBL_CONF_GRID y el SP de cargue de OPEX."""

    def __init__(self, repo):
        self.repo = repo

    def fetch_all(self, sql, params=None):
        if "TBL_CONF_GRID" in sql:
            columns = self.repo.grid.get((params or {}).get("str_id", "").lower())
            return [(json.dumps(columns, ensure_ascii=False),)] if columns is not None else []
        raise NotImplementedError("Consulta no soportada por el doble en memoria")

    def execute_statement(self, sql, params=None):
        raise NotImplementedError("Sentencia no soportada por el doble en memoria")

    def execute_sp(self, procedure_name, params):
        if procedure_name != "ADMMPP_PR.SP_MERGE_VIV_TASAS_OPEX":
            raise NotImplementedError("Procedimiento no soportado por el doble en memoria")
        repo = self.repo
        with repo._lock:
            if repo.fail_on_replace:
                raise RepositoryError("fallo simulado")  # antes de tocar _data: todo o nada
            result, new = sp.run(params["items_json"], bool(params.get("truncate", 0)), productos=repo.productos,
                                 segmentos=repo.segmentos, lineas=repo.lineas, table=repo._data, now=repo.clock(),
                                 producto_default=config.producto_vivienda())
            if result.ok:
                repo._data = new
            return (result.ok, result.message, result.insertados, result.actualizados, result.afectados)


class InMemoryOpexHomeLoanRepository(OpexHomeLoanRepository):
    def __init__(self, segmentos=None, lineas=None, plazos=None, grid=None, clock=_now):
        self.segmentos = list(SEED_SEGMENTOS if segmentos is None else segmentos)
        self.lineas = list(SEED_LINEAS if lineas is None else lineas)
        self.productos = {k: ";".join(str(p) for p in v) for k, v in (SEED_PLAZOS if plazos is None else plazos).items()}
        self.grid = {k.lower(): list(v) for k, v in (SEED_GRID if grid is None else grid).items()}
        self.clock = clock
        self._data, self._audit = [], []
        self._lock = threading.Lock()
        self.fail_on_replace = False  # solo para pruebas: simula una caida (conexion) durante el cargue
        self.db = InMemoryDb(self)

    def reset(self):
        with self._lock:
            self._data, self._audit = [], []

    def count_all(self):
        with self._lock:
            return len(self._data)

    def log_audit(self, user, file_name, processed_at, ok, inserted, previous, detail):
        with self._lock:
            if ok:
                self._audit.append(OpexHomeLoanAudit(fecha_hora=processed_at, usuario=user, resultado="EXITOSO",
                                                     nombre_archivo=file_name, registros_nuevos=inserted, registros_anteriores=previous))
            else:
                self._audit.append(OpexHomeLoanAudit(fecha_hora=processed_at, usuario=user, resultado="RECHAZADO",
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
