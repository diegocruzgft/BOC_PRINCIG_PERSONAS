"""TO_113: adaptadores del repositorio de % disponibilidad de depositos actuales: en memoria (sandbox y pruebas) y SQL Server
(ESCRITO, NO EJECUTADO). Datos ficticios; sin secretos."""
import threading
from datetime import datetime, timezone
from decimal import Decimal

from .. import config
from ..ports import DepositsRepository, RepositoryError
from .in_memory import iso, _now

try:
    import pyodbc  # noqa: F401
except ImportError:  # pragma: no cover
    pyodbc = None


class InMemoryDepositsRepository(DepositsRepository):
    def __init__(self, clock=_now):
        self.clock = clock
        self._rows = []
        self._lock = threading.Lock()

    def reset(self):
        with self._lock:
            self._rows = []

    def save(self, value, user):
        with self._lock:
            row = {"usuario": user, "fecha_hora": iso(self.clock()), "valor": Decimal(value)}
            self._rows.append(row)
            return dict(row)

    def get_last(self):
        with self._lock:
            return dict(self._rows[-1]) if self._rows else None


class SqlServerDepositsRepository(DepositsRepository):
    """Usa la vista nueva VW_PORC_DEPOSITOS_ACT_ULTIMO y la tabla de sandbox (db/sql/08_*.sql)."""

    def __init__(self, connect=None):
        from .sql_server import SqlServerOpexViviendaRepository
        self._connect = connect or SqlServerOpexViviendaRepository._default_connect

    @staticmethod
    def _row(r):
        return None if r is None else {"usuario": r[1], "fecha_hora": r[0].strftime("%Y-%m-%dT%H:%M:%SZ"), "valor": Decimal(str(r[2]))}

    def save(self, value, user):
        try:
            with self._connect() as cn:
                cn.cursor().execute("INSERT INTO ADMMPP.TBL_PORC_DEPOSITOS_ACT_SANDBOX (VALOR, USUARIO_CARGUE, FECHA_CARGUE) "
                                    "VALUES (?, ?, SYSUTCDATETIME())", (str(value), user))
        except Exception as exc:
            raise RepositoryError(str(exc))
        return self.get_last()

    def get_last(self):
        with self._connect() as cn:
            r = cn.cursor().execute("SELECT FECHA_CARGUE, USUARIO_CARGUE, VALOR FROM %s" % config.DEPOSITS_VIEW).fetchone()
        return self._row(r)
