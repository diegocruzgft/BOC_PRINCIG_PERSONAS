"""Acceso comun a SQL Server (pyodbc) para los repositorios de la Ola 4. ESCRITO Y NO EJECUTADO: no hay SQL Server ni pyodbc en el
entorno de construccion. Conexion solo por variables de entorno (SQL_SERVER, SQL_DATABASE, SQL_USER, SQL_PASSWORD); sin secretos.
(En el real se reutiliza la conexion existente del proyecto; este modulo solo evita repetir las mismas lineas en cada repositorio.)"""
try:  # import protegido: el sandbox funciona sin pyodbc
    import pyodbc
except ImportError:  # pragma: no cover
    pyodbc = None

import config
from domain.exceptions import RepositoryError


def connect():
    if pyodbc is None:
        raise RepositoryError("pyodbc no esta instalado")
    cs = ("DRIVER={%s};SERVER=%s;DATABASE=%s;UID=%s;PWD=%s;TrustServerCertificate=yes"
          % (config.env("SQL_DRIVER", "ODBC Driver 18 for SQL Server"), config.env("SQL_SERVER"),
             config.env("SQL_DATABASE"), config.env("SQL_USER"), config.env("SQL_PASSWORD")))
    return pyodbc.connect(cs, autocommit=True)  # los SP manejan su propia transaccion


def like_pattern(text):
    """Patron LIKE 'contiene' con los comodines del texto escapados (usar con ESCAPE '\\')."""
    return "%" + text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_").replace("[", "\\[") + "%"
