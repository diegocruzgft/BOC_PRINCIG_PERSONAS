"""Adaptador SQL Server via pyodbc. ESCRITO Y NO EJECUTADO: no hay SQL Server ni pyodbc en el entorno de construccion.
Conexion solo por variables de entorno (SQL_SERVER, SQL_DATABASE, SQL_USER, SQL_PASSWORD); sin secretos en el codigo."""
import json
import os

try:  # import protegido: el sandbox funciona sin pyodbc
    import pyodbc
except ImportError:  # pragma: no cover
    pyodbc = None

from .. import config, paging
from ..domain import Catalogs
from ..ports import OpexViviendaRepository, RepositoryError

COLS = "SEGMENTO, LINEA, RANGO_PLAZO_INFERIOR, RANGO_MONTO_INFERIOR, OPEX_EA, FECHA_CARGUE, USUARIO_CARGUE"
SORT_COLUMNS = {"segmento": "SEGMENTO", "linea": "LINEA", "rango_plazo_inferior": "RANGO_PLAZO_INFERIOR",
                "rango_monto_inferior": "RANGO_MONTO_INFERIOR", "opex_ea": "OPEX_EA"}  # lista blanca MPP_002
DEFAULT_ORDER = ("segmento", "linea", "rango_plazo_inferior", "rango_monto_inferior")


def _like(text):
    return "%" + text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_").replace("[", "\\[") + "%"


def _iso(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ") if dt else None


class SqlServerOpexViviendaRepository(OpexViviendaRepository):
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

    def get_catalogs(self, producto):
        seg = [r[0] for r in self._all("SELECT NOMBRE FROM ADMMPP.SEGMENTOS WHERE ACTIVO = 1")]
        lin = [r[0] for r in self._all("SELECT NOMBRE FROM ADMMPP.LINEAS_CREDITO WHERE ACTIVO = 1")]
        plz = {r[0] for r in self._all("SELECT PLAZO FROM ADMMPP.PRODUCTO_PLAZOS WHERE PRODUCTO = ? AND ACTIVO = 1", (producto,))}
        return Catalogs(seg, lin, plz)

    def replace_all(self, records, user, file_name):
        payload = json.dumps([{"SEGMENTO": r["segmento"], "LINEA": r["linea"],
                               "RANGO_PLAZO_INFERIOR": r["rango_plazo_inferior"],
                               "RANGO_MONTO_INFERIOR": r["rango_monto_inferior"],
                               "OPEX_EA": float(r["opex_ea"])} for r in records])
        try:
            with self._connect() as cn:
                row = cn.cursor().execute(
                    "EXEC ADMMPP_PR.SP_MERGE_OPEX_VIVIENDA @JSON=?, @USUARIO=?, @NOMBRE_ARCHIVO=?, @PRODUCTO=?",
                    (payload, user, file_name, config.producto_vivienda())).fetchone()
            return {"loaded": row[0], "replaced": row[1], "fecha_hora": _iso(row[2])}
        except Exception as exc:  # el SP hizo ROLLBACK
            raise RepositoryError(str(exc))

    def log_rejection(self, user, file_name, detail):
        with self._connect() as cn:
            cn.cursor().execute("EXEC ADMMPP_PR.SP_AUDITAR_RECHAZO_OPEX_VIVIENDA @USUARIO=?, @NOMBRE_ARCHIVO=?, @DETALLE=?",
                                (user, file_name, detail))

    def query(self, filters, req):
        view = config.VIEWS_BY_PARAM_TYPE[config.PARAM_TYPE]
        where, params = [], []
        for f, col in (("segmento", "SEGMENTO"), ("linea", "LINEA")):
            if filters.get(f):
                where.append("%s LIKE ? ESCAPE '\\'" % col)
                params.append(_like(filters[f]))
        for f, col in (("rango_plazo_inferior", "RANGO_PLAZO_INFERIOR"), ("rango_monto_inferior", "RANGO_MONTO_INFERIOR")):
            if filters.get(f) is not None:
                where.append("%s = ?" % col)
                params.append(filters[f])
        w = (" WHERE " + " AND ".join(where)) if where else ""
        total = self._all("SELECT COUNT(*) FROM %s%s" % (view, w), params)[0][0]
        order = paging.sql_order_by(req, SORT_COLUMNS, DEFAULT_ORDER)  # MPP_002: orden y pagina en SQL
        rows = self._all("SELECT %s FROM %s%s %s OFFSET ? ROWS FETCH NEXT ? ROWS ONLY" % (COLS, view, w, order),
                         params + [(req.page - 1) * req.size, req.size])
        return [{"segmento": r[0], "linea": r[1], "rango_plazo_inferior": r[2], "rango_monto_inferior": r[3],
                 "opex_ea": r[4], "fecha_cargue": _iso(r[5]), "usuario_cargue": r[6]} for r in rows], total

    def get_last_load(self):
        rows = self._all("SELECT TOP (1) USUARIO, FECHA_HORA FROM ADMMPP.TBL_AUDITORIA_OPEX_VIVIENDA "
                         "WHERE RESULTADO = 'EXITOSO' ORDER BY ID_AUDITORIA DESC")
        return {"usuario": rows[0][0], "fecha_hora": _iso(rows[0][1])} if rows else None

    def get_audit(self, page, page_size):
        total = self._all("SELECT COUNT(*) FROM ADMMPP.TBL_AUDITORIA_OPEX_VIVIENDA")[0][0]
        rows = self._all("SELECT ID_AUDITORIA, FECHA_HORA, USUARIO, RESULTADO, NOMBRE_ARCHIVO, REGISTROS_NUEVOS, "
                         "REGISTROS_ANTERIORES, DETALLE FROM ADMMPP.TBL_AUDITORIA_OPEX_VIVIENDA "
                         "ORDER BY ID_AUDITORIA DESC OFFSET ? ROWS FETCH NEXT ? ROWS ONLY", ((page - 1) * page_size, page_size))
        return [{"id": r[0], "fecha_hora": _iso(r[1]), "usuario": r[2], "resultado": r[3], "nombre_archivo": r[4],
                 "registros_nuevos": r[5], "registros_anteriores": r[6], "detalle": r[7]} for r in rows], total
