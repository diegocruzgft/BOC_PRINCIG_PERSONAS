"""Acceso a SQL Server (pyodbc) usado por los repositorios. ESCRITO Y NO EJECUTADO: no hay SQL Server ni pyodbc en el entorno de
construccion. Conexion solo por variables de entorno (SQL_SERVER, SQL_DATABASE, SQL_USER, SQL_PASSWORD); sin secretos en el codigo.
Interfaz: fetch_all(sql, params) -> filas; execute_sp(procedure_name, params) -> primera fila de salida; execute_statement(sql, params).
params: dict (marcadores :nombre) o secuencia (marcadores ?)."""
import re
from typing import Any, Dict, Optional, Sequence, Union

try:  # import protegido: el sandbox funciona sin pyodbc
    import pyodbc
except ImportError:  # pragma: no cover
    pyodbc = None

import config
from domain.exceptions import RepositoryError

_NAMED = re.compile(r":([A-Za-z_][A-Za-z0-9_]*)")
_IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*(\.[A-Za-z_][A-Za-z0-9_]*)?$")


def _default_connect():
    if pyodbc is None:
        raise RepositoryError("pyodbc no esta instalado")
    cs = ("DRIVER={%s};SERVER=%s;DATABASE=%s;UID=%s;PWD=%s;TrustServerCertificate=yes"
          % (config.env("SQL_DRIVER", "ODBC Driver 18 for SQL Server"), config.env("SQL_SERVER"),
             config.env("SQL_DATABASE"), config.env("SQL_USER"), config.env("SQL_PASSWORD")))
    return pyodbc.connect(cs, autocommit=True)  # el SP maneja su propia transaccion


class SqlServerDb:
    def __init__(self, connect=None):
        self._connect = connect or _default_connect

    @staticmethod
    def _bind(sql: str, params: Union[Dict[str, Any], Sequence, None]):
        if isinstance(params, dict):
            names = _NAMED.findall(sql)
            return _NAMED.sub("?", sql), [params[n] for n in names]
        return sql, list(params or ())

    def fetch_all(self, sql: str, params: Union[Dict[str, Any], Sequence, None] = None):
        sql, values = self._bind(sql, params)
        with self._connect() as cn:
            return cn.cursor().execute(sql, values).fetchall()

    def execute_statement(self, sql: str, params: Optional[Sequence] = None) -> None:
        sql, values = self._bind(sql, params)
        with self._connect() as cn:
            cn.cursor().execute(sql, values)

    def execute_sp(self, procedure_name: str, params: Dict[str, Any]):
        """EXEC <esquema>.<sp> @p1=?, @p2=? ; devuelve la fila de salida (ok, message, insertados, actualizados, afectados)."""
        if not _IDENTIFIER.match(procedure_name) or not all(_IDENTIFIER.match(k) for k in params):
            raise ValueError("Nombre de procedimiento o parámetro no válido.")
        assignments = ", ".join("@%s=?" % k for k in params)
        with self._connect() as cn:
            return cn.cursor().execute("EXEC %s %s" % (procedure_name, assignments), list(params.values())).fetchone()
