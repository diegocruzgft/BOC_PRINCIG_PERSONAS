"""OpexHomeLoanRepository: acceso a datos SQL Server (pyodbc) del parametro OPEX Vivienda. SOLO accede a datos: no valida
negocio (eso es del caso de uso) y no conoce HTTP ni casos de uso. Devuelve entidades de dominio.
ESCRITO Y NO EJECUTADO: no hay SQL Server ni pyodbc en el entorno de construccion.
Conexion solo por variables de entorno (SQL_SERVER, SQL_DATABASE, SQL_USER, SQL_PASSWORD); sin secretos en el codigo.
Consultas parametrizadas; mapeo EXPLICITO columna fisica -> atributo (ver _COLUMNS y _AUDIT_COLUMNS).
Metodos: get_all, get_last_load, get_audit, merge (llama SP_MERGE_VIV_TASAS_OPEX con @items_json y @truncate, interpreta ok/message
y escribe la auditoria app-side), log_rejection (auditoria de un rechazo previo al SP, p. ej. estructura del Excel).
Las validaciones de negocio (pasos 1 a 11 del SP) viven en el SP: aqui no se repiten.
El doble de pruebas en memoria (in_memory_opex_home_loan_repository.py) implementa esta misma interfaz."""
import logging
from datetime import datetime, timezone
from typing import List, Optional, Tuple

try:  # import protegido: el sandbox funciona sin pyodbc
    import pyodbc
except ImportError:  # pragma: no cover
    pyodbc = None

import config
from domain.entities.parameters_home_loan.opex_home_loan import OpexHomeLoan
from domain.entities.parameters_home_loan.opex_home_loan_audit import OpexHomeLoanAudit
from domain.entities.parameters_home_loan.sp_load_result import SpLoadResult
from domain.exceptions import RepositoryError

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


class OpexHomeLoanRepository:
    def __init__(self, connect=None):
        self._connect = connect or self._default_connect

    @staticmethod
    def _default_connect():
        if pyodbc is None:
            raise RepositoryError("pyodbc no esta instalado")
        cs = ("DRIVER={%s};SERVER=%s;DATABASE=%s;UID=%s;PWD=%s;TrustServerCertificate=yes"
              % (config.env("SQL_DRIVER", "ODBC Driver 18 for SQL Server"), config.env("SQL_SERVER"),
                 config.env("SQL_DATABASE"), config.env("SQL_USER"), config.env("SQL_PASSWORD")))
        return pyodbc.connect(cs, autocommit=True)  # el SP maneja su propia transaccion

    def _all(self, sql, params=()):
        with self._connect() as cn:
            return cn.cursor().execute(sql, params).fetchall()

    def merge(self, items_json: str, truncate: bool, user: str, file_name: str, processed_at) -> SpLoadResult:
        """Llama el SP (una sola transaccion dentro del SP) y audita con su ok/message. Lanza RepositoryError solo si
        la llamada falla (conexion); un rechazo de negocio NO es excepcion: vuelve como ok=False y message."""
        try:
            with self._connect() as cn:
                previous = cn.cursor().execute("SELECT COUNT(*) FROM ADMMPP.TBL_VIV_TASAS_OPEX").fetchone()[0]
                row = cn.cursor().execute("EXEC ADMMPP_PR.SP_MERGE_VIV_TASAS_OPEX @items_json=?, @truncate=?",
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
        """Auditoria de un rechazo que ocurre ANTES de llamar al SP (estructura del archivo). Insercion directa."""
        self._audit_row(user, file_name, datetime.now(timezone.utc).replace(microsecond=0, tzinfo=None),
                        SpLoadResult(ok=False, message=detail))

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
