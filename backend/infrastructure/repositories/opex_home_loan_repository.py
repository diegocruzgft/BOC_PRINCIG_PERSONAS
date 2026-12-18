"""OpexHomeLoanRepository: acceso a datos SQL Server (pyodbc) del parametro OPEX Vivienda. SOLO accede a datos: no valida
negocio (eso es del caso de uso) y no conoce HTTP ni casos de uso. Devuelve entidades de dominio.
ESCRITO Y NO EJECUTADO: no hay SQL Server ni pyodbc en el entorno de construccion.
Conexion solo por variables de entorno (SQL_SERVER, SQL_DATABASE, SQL_USER, SQL_PASSWORD); sin secretos en el codigo.
Consultas parametrizadas; mapeo EXPLICITO columna fisica -> atributo (ver _COLUMNS y _AUDIT_COLUMNS).
Hereda de VivOpexRepository (plantilla de cargue: bulk_upsert -> SP_MERGE_VIV_TASAS_OPEX con @items_json y @truncate, y
get_columns_excel -> ADMMPP.TBL_CONF_GRID) y agrega las lecturas de la grilla y la auditoria app-side: get_all, get_last_load,
get_audit, count_all, log_audit. Las validaciones de negocio (pasos 1 a 11 del SP) viven en el SP: aqui no se repiten.
El doble de pruebas en memoria (in_memory_opex_home_loan_repository.py) implementa esta misma interfaz."""
import logging
from typing import List, Optional, Tuple

import config
from domain.entities.parameters_home_loan.opex_home_loan import OpexHomeLoan
from domain.entities.parameters_home_loan.opex_home_loan_audit import OpexHomeLoanAudit
from infrastructure.repositories.sql_server_db import SqlServerDb
from infrastructure.repositories.viv_opex_repository import VivOpexRepository

log = logging.getLogger(__name__)
AUDIT_TABLE = "ADMMPP.TBL_VIV_AUDITORIA_TASAS_OPEX"
# Mapeo explicito (columna fisica -> atributo del dominio), en el orden del SELECT
_COLUMNS = (("STR_SEGMENTO", "segmento"), ("STR_LINEA", "linea"),
            ("NUM_RANGO_PLAZO_INFERIOR", "rango_plazo_inferior"), ("NUM_RANGO_MONTO_INFERIOR", "rango_monto_inferior"),
            ("NUM_OPEX_EA", "opex_ea"), ("DTM_FECHA_CREACION", "fecha_cargue"), ("STR_USUARIO_CREACION", "usuario_cargue"))
_AUDIT_COLUMNS = (("NUM_ID_AUDITORIA", "id"), ("DTM_FECHA_HORA", "fecha_hora"), ("STR_USUARIO", "usuario"),
                  ("STR_RESULTADO", "resultado"), ("STR_NOMBRE_ARCHIVO", "nombre_archivo"),
                  ("NUM_REGISTROS_NUEVOS", "registros_nuevos"), ("NUM_REGISTROS_ANTERIORES", "registros_anteriores"),
                  ("STR_DETALLE", "detalle"))
_PHYSICAL = dict((attr, col) for col, attr in _COLUMNS)
ORDER = "ORDER BY STR_SEGMENTO ASC, STR_LINEA ASC, NUM_RANGO_PLAZO_INFERIOR ASC, NUM_RANGO_MONTO_INFERIOR ASC"


def _like(text):
    return "%" + text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_").replace("[", "\\[") + "%"


class OpexHomeLoanRepository(VivOpexRepository):
    def __init__(self, connect=None):
        super().__init__(SqlServerDb(connect))

    def _all(self, sql, params=()):
        return self.db.fetch_all(sql, params)

    def count_all(self) -> int:
        return self._all("SELECT COUNT(*) FROM ADMMPP.TBL_VIV_TASAS_OPEX")[0][0]

    def log_audit(self, user: str, file_name: str, processed_at, ok: bool, inserted: Optional[int], previous: Optional[int], detail: Optional[str]) -> None:
        """Auditoria app-side del cargue (exitoso o rechazado). La auditoria no debe tapar el resultado del cargue: el llamador la protege."""
        self.db.execute_statement(
            "INSERT INTO %s (DTM_FECHA_HORA, STR_USUARIO, STR_RESULTADO, STR_NOMBRE_ARCHIVO, NUM_REGISTROS_NUEVOS, "
            "NUM_REGISTROS_ANTERIORES, STR_DETALLE) VALUES (?, ?, ?, ?, ?, ?, ?)" % AUDIT_TABLE,
            (processed_at, user, "EXITOSO" if ok else "RECHAZADO", file_name,
             inserted if ok else None, previous if ok else None, None if ok else (detail or "")[:2000]))

    def get_all(self, filters: dict, page: int, page_size: int) -> Tuple[List[OpexHomeLoan], int]:
        """filters: dict de los 4 campos de la llave (None = sin filtro). Orden ascendente de la HU (se aplica aqui:
        la vista no lo garantiza). Paginado. -> (entidades, total)."""
        view = config.VIEWS_BY_PARAM_TYPE[config.PARAM_TYPE]
        where, params = [], []
        for f in ("segmento", "linea"):
            if filters.get(f):
                where.append("%s LIKE ? ESCAPE '\\'" % _PHYSICAL[f])
                params.append(_like(filters[f]))
        for f in ("rango_plazo_inferior", "rango_monto_inferior"):
            if filters.get(f) is not None:
                where.append("%s = ?" % _PHYSICAL[f])
                params.append(filters[f])
        w = (" WHERE " + " AND ".join(where)) if where else ""
        total = self._all("SELECT COUNT(*) FROM %s%s" % (view, w), params)[0][0]
        cols = ", ".join(col for col, _ in _COLUMNS)
        rows = self._all("SELECT %s FROM %s%s %s OFFSET ? ROWS FETCH NEXT ? ROWS ONLY" % (cols, view, w, ORDER),
                         params + [(page - 1) * page_size, page_size])
        return [OpexHomeLoan(**{attr: r[i] for i, (_, attr) in enumerate(_COLUMNS)}) for r in rows], total

    def get_last_load(self) -> Optional[OpexHomeLoanAudit]:
        rows = self._all("SELECT TOP (1) STR_USUARIO, DTM_FECHA_HORA FROM %s "
                         "WHERE STR_RESULTADO = 'EXITOSO' ORDER BY NUM_ID_AUDITORIA DESC" % AUDIT_TABLE)
        return OpexHomeLoanAudit(usuario=rows[0][0], fecha_hora=rows[0][1], resultado="EXITOSO") if rows else None

    def get_audit(self, page: int, page_size: int) -> Tuple[List[OpexHomeLoanAudit], int]:
        """Mas reciente primero. -> (entidades, total)."""
        total = self._all("SELECT COUNT(*) FROM %s" % AUDIT_TABLE)[0][0]
        cols = ", ".join(col for col, _ in _AUDIT_COLUMNS)
        rows = self._all("SELECT %s FROM %s ORDER BY NUM_ID_AUDITORIA DESC OFFSET ? ROWS FETCH NEXT ? ROWS ONLY"
                         % (cols, AUDIT_TABLE), ((page - 1) * page_size, page_size))
        return [OpexHomeLoanAudit(**{attr: r[i] for i, (_, attr) in enumerate(_AUDIT_COLUMNS)}) for r in rows], total
