"""CurrentWeightedProfitabilityHomeLoanRepository: acceso a datos SQL Server (pyodbc) del parametro RP Actual Vivienda.
SOLO accede a datos: NO valida negocio (los pasos 1 a 11 del SP los hace el SP; escala, ponderacion y Piso<=Techo, por
confirmar, son del caso de uso) y no conoce HTTP ni casos de uso. Devuelve entidades de dominio. ESCRITO Y NO EJECUTADO: no hay SQL Server ni pyodbc en el entorno.
Reutiliza por nombre la conexion (sql_server_db) y _like (viv_opex_grid_repository.py) (misma conexion por variables de entorno).
Metodos: get_all, get_last_load, get_audit, merge (llama SP_MERGE_VIV_TASAS_RNTB_PND_CT con @items_json y @truncate, interpreta
ok/message y escribe la auditoria app-side), log_rejection (auditoria de un rechazo previo al SP, p. ej. estructura del Excel).
El doble de pruebas en memoria (in_memory_current_weighted_profitability_home_loan_repository.py) implementa esta interfaz."""
import logging
from datetime import datetime, timezone
from typing import List, Optional, Tuple

import config
from domain.entities.parameters_home_loan.current_weighted_profitability_home_loan import CurrentWeightedProfitabilityHomeLoan
from domain.entities.parameters_home_loan.current_weighted_profitability_home_loan_audit import CurrentWeightedProfitabilityHomeLoanAudit
from domain.entities.parameters_home_loan.sp_load_result import SpLoadResult
from domain.exceptions import RepositoryError
from infrastructure.repositories.sql_server_db import _default_connect
from infrastructure.repositories.viv_opex_grid_repository import _like

log = logging.getLogger(__name__)
AUDIT_TABLE = "ADMMPP.TBL_VIV_AUD_TASAS_RNTB_PND_CT"
# Mapeo explicito (columna fisica -> atributo del dominio), en el orden del SELECT
_COLUMNS = (("STR_SEGMENTO", "segmento"), ("STR_LINEA", "linea"), ("NUM_RANGO_INFERIOR_RP_ACTUAL", "rango_inferior"),
            ("STR_CLUSTER", "cluster"), ("STR_RANGO_CLUSTER", "rango_cluster"), ("NUM_PISO_RP_ACTUAL", "piso"),
            ("NUM_TECHO_RP_ACTUAL", "techo"), ("NUM_POND_PORTAFOLIO_ACTUAL", "pond_actual"),
            ("NUM_POND_PORTAFOLIO_NUEVO", "pond_nuevo"), ("DTM_FECHA_CREACION", "fecha_cargue"),
            ("STR_USUARIO_CREACION", "usuario_cargue"))
_AUDIT_COLUMNS = (("NUM_ID_AUDITORIA", "id"), ("DTM_FECHA_HORA", "fecha_hora"), ("STR_USUARIO", "usuario"),
                  ("STR_RESULTADO", "resultado"), ("STR_NOMBRE_ARCHIVO", "nombre_archivo"),
                  ("NUM_REGISTROS_NUEVOS", "registros_nuevos"), ("NUM_REGISTROS_ANTERIORES", "registros_anteriores"),
                  ("STR_DETALLE", "detalle"))
_PHYSICAL = dict((attr, col) for col, attr in _COLUMNS)
ORDER = ("ORDER BY STR_SEGMENTO ASC, STR_LINEA ASC, NUM_RANGO_INFERIOR_RP_ACTUAL ASC, STR_CLUSTER ASC, STR_RANGO_CLUSTER ASC")


class CurrentWeightedProfitabilityHomeLoanRepository:
    def __init__(self, connect=None):
        self._connect = connect or _default_connect

    def _all(self, sql, params=()):
        with self._connect() as cn:
            return cn.cursor().execute(sql, params).fetchall()

    def merge(self, items_json: str, truncate: bool, user: str, file_name: str, processed_at) -> SpLoadResult:
        """Llama el SP (una sola transaccion dentro del SP) y audita con su ok/message. Lanza RepositoryError solo si
        la llamada falla (conexion); un rechazo de negocio NO es excepcion: vuelve como ok=False y message."""
        try:
            with self._connect() as cn:
                previous = cn.cursor().execute("SELECT COUNT(*) FROM ADMMPP.TBL_VIV_TASAS_RENTAB_POND_ACT").fetchone()[0]
                row = cn.cursor().execute("EXEC ADMMPP_PR.SP_MERGE_VIV_TASAS_RNTB_PND_CT @items_json=?, @truncate=?",
                                          (items_json, 1 if truncate else 0)).fetchone()
        except Exception as exc:
            raise RepositoryError(str(exc))
        result = SpLoadResult(ok=bool(row[0]), message=row[1], insertados=row[2], actualizados=row[3], afectados=row[4],
                              registros_anteriores=previous, fecha_hora=processed_at)
        try:  # la auditoria no debe tapar el resultado del SP (que ya hizo su commit o rollback)
            self._audit_row(user, file_name, processed_at, result)
        except Exception:
            log.exception("No se pudo escribir la auditoria del cargue")
        return result

    def _audit_row(self, user, file_name, processed_at, result: SpLoadResult):
        with self._connect() as cn:
            cn.cursor().execute(
                "INSERT INTO %s (DTM_FECHA_HORA, STR_USUARIO, STR_RESULTADO, STR_NOMBRE_ARCHIVO, NUM_REGISTROS_NUEVOS, "
                "NUM_REGISTROS_ANTERIORES, STR_DETALLE) VALUES (?, ?, ?, ?, ?, ?, ?)" % AUDIT_TABLE,
                (processed_at, user, "EXITOSO" if result.ok else "RECHAZADO", file_name,
                 result.insertados if result.ok else None, result.registros_anteriores if result.ok else None,
                 None if result.ok else (result.message or "")[:2000]))

    def log_rejection(self, user: str, file_name: str, detail: str) -> None:
        """Auditoria de un rechazo que ocurre ANTES de llamar al SP (estructura del archivo, reglas por confirmar)."""
        self._audit_row(user, file_name, datetime.now(timezone.utc).replace(microsecond=0, tzinfo=None),
                        SpLoadResult(ok=False, message=detail))

    def get_all(self, filters: dict, page: int, page_size: int) -> Tuple[List[CurrentWeightedProfitabilityHomeLoan], int]:
        """filters: segmento, linea, cluster, rango_cluster (None = sin filtro; contiene, sin distinguir mayusculas).
        Orden ascendente de la HU (se aplica aqui: la vista no lleva ORDER BY). Paginado. -> (entidades, total)."""
        view = config.VIEWS_BY_PARAM_TYPE[config.CWP_PARAM_TYPE]
        where, params = [], []
        for f in config.CWP_TEXT_FIELDS:
            if filters.get(f):
                where.append("%s LIKE ? ESCAPE '\\'" % _PHYSICAL[f])
                params.append(_like(filters[f]))
        w = (" WHERE " + " AND ".join(where)) if where else ""
        total = self._all("SELECT COUNT(*) FROM %s%s" % (view, w), params)[0][0]
        cols = ", ".join(col for col, _ in _COLUMNS)
        rows = self._all("SELECT %s FROM %s%s %s OFFSET ? ROWS FETCH NEXT ? ROWS ONLY" % (cols, view, w, ORDER),
                         params + [(page - 1) * page_size, page_size])
        return [CurrentWeightedProfitabilityHomeLoan(**{attr: r[i] for i, (_, attr) in enumerate(_COLUMNS)}) for r in rows], total

    def get_last_load(self) -> Optional[CurrentWeightedProfitabilityHomeLoanAudit]:
        rows = self._all("SELECT TOP (1) STR_USUARIO, DTM_FECHA_HORA FROM %s "
                         "WHERE STR_RESULTADO = 'EXITOSO' ORDER BY NUM_ID_AUDITORIA DESC" % AUDIT_TABLE)
        return (CurrentWeightedProfitabilityHomeLoanAudit(usuario=rows[0][0], fecha_hora=rows[0][1], resultado="EXITOSO")
                if rows else None)

    def get_audit(self, page: int, page_size: int) -> Tuple[List[CurrentWeightedProfitabilityHomeLoanAudit], int]:
        """Mas reciente primero. -> (entidades, total)."""
        total = self._all("SELECT COUNT(*) FROM %s" % AUDIT_TABLE)[0][0]
        cols = ", ".join(col for col, _ in _AUDIT_COLUMNS)
        rows = self._all("SELECT %s FROM %s ORDER BY NUM_ID_AUDITORIA DESC OFFSET ? ROWS FETCH NEXT ? ROWS ONLY"
                         % (cols, AUDIT_TABLE), ((page - 1) * page_size, page_size))
        return [CurrentWeightedProfitabilityHomeLoanAudit(**{attr: r[i] for i, (_, attr) in enumerate(_AUDIT_COLUMNS)})
                for r in rows], total
