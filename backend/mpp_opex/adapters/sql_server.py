"""Adaptador SQL Server via pyodbc. ESCRITO Y NO EJECUTADO: no hay SQL Server ni pyodbc en el entorno de construccion.
Conexion solo por variables de entorno (SQL_SERVER, SQL_DATABASE, SQL_USER, SQL_PASSWORD); sin secretos en el codigo.
Las sentencias se arman desde el spec de cada parametro (specs.py) y coinciden con el SQL generado en db/sql/."""
import json
import os
from decimal import Decimal

try:  # import protegido: el sandbox funciona sin pyodbc
    import pyodbc
except ImportError:  # pragma: no cover
    pyodbc = None

from .. import config
from ..domain import Catalogs
from ..ports import DEFAULT_TYPE, ParamRepository, RecordNotFound, RepositoryError
from ..specs import CATALOGS, SPECS


def _like(text):
    return "%" + text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_").replace("[", "\\[") + "%"


def _iso(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ") if dt else None


def _to_sql(col, v):
    if col.kind == "bool":
        return 1 if v else 0
    if isinstance(v, Decimal):
        return float(v)
    return v


def _from_sql(col, v):
    if col.kind == "bool":
        return bool(v)
    if col.kind in ("pct", "pct_points"):
        return Decimal(str(v)).normalize()
    return v


class SqlServerParamRepository(ParamRepository):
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
        extra = {name: [r[0] for r in self._all("SELECT NOMBRE FROM %s WHERE ACTIVO = 1" % table)]
                 for name, (_, table, _) in CATALOGS.items() if name not in ("segmentos", "lineas")}
        pairs = self._all("SELECT PRODUCTO, PLAZO FROM ADMMPP.PRODUCTO_PLAZOS WHERE ACTIVO = 1")
        by_prod = {}
        for p, z in pairs:
            by_prod.setdefault(p, []).append(z)
        extra["plazos_por_producto"] = by_prod
        seg = [r[0] for r in self._all("SELECT NOMBRE FROM ADMMPP.SEGMENTOS WHERE ACTIVO = 1")]
        lin = [r[0] for r in self._all("SELECT NOMBRE FROM ADMMPP.LINEAS_CREDITO WHERE ACTIVO = 1")]
        return Catalogs(seg, lin, set(by_prod.get(producto, [])), extra)

    def replace_all(self, records, user, file_name, param_type=DEFAULT_TYPE):
        spec = SPECS[param_type]
        payload = json.dumps([{c.field.upper(): _to_sql(c, r[c.field]) for c in spec.columns} for r in records])
        sql, args = "EXEC %s @JSON=?, @USUARIO=?, @NOMBRE_ARCHIVO=?" % spec.sp_merge, [payload, user, file_name]
        if spec.uses_fixed_producto:
            sql, args = sql + ", @PRODUCTO=?", args + [config.producto_vivienda()]
        try:
            with self._connect() as cn:
                row = cn.cursor().execute(sql, args).fetchone()
            return {"loaded": row[0], "replaced": row[1], "fecha_hora": _iso(row[2])}
        except Exception as exc:  # el SP hizo ROLLBACK
            raise RepositoryError(str(exc))

    def log_rejection(self, user, file_name, detail, param_type=DEFAULT_TYPE):
        spec = SPECS[param_type]
        with self._connect() as cn:
            cn.cursor().execute("EXEC %s @USUARIO=?, @NOMBRE_ARCHIVO=?, @DETALLE=?" % spec.sp_reject, (user, file_name, detail))

    @staticmethod
    def _order(spec):
        return "ORDER BY " + ", ".join(c.upper() + (" DESC" if spec.col(c).kind == "bool" else " ASC") for c in spec.sort)

    def query(self, filters, page, page_size, param_type=DEFAULT_TYPE):
        spec = SPECS[param_type]
        where, params = [], []
        for f, v in filters.items():
            if v is None:
                continue
            if spec.col(f).kind == "catalog":
                where.append("%s LIKE ? ESCAPE '\\'" % f.upper())
                params.append(_like(v))
            else:
                where.append("%s = ?" % f.upper())
                params.append(_to_sql(spec.col(f), v))
        w = (" WHERE " + " AND ".join(where)) if where else ""
        cols = ", ".join([c.field.upper() for c in spec.columns] + ["FECHA_CARGUE", "USUARIO_CARGUE"])
        total = self._all("SELECT COUNT(*) FROM %s%s" % (spec.view, w), params)[0][0]
        rows = self._all("SELECT %s FROM %s%s %s OFFSET ? ROWS FETCH NEXT ? ROWS ONLY" % (cols, spec.view, w, self._order(spec)),
                         params + [(page - 1) * page_size, page_size])
        n = len(spec.columns)
        return [dict({c.field: _from_sql(c, r[i]) for i, c in enumerate(spec.columns)},
                     fecha_cargue=_iso(r[n]), usuario_cargue=r[n + 1]) for r in rows], total

    def get_last_load(self, param_type=DEFAULT_TYPE):
        rows = self._all("SELECT TOP (1) USUARIO, FECHA_HORA FROM %s WHERE RESULTADO IN ('EXITOSO', 'EDICION') "
                         "ORDER BY ID_AUDITORIA DESC" % SPECS[param_type].audit_table)
        return {"usuario": rows[0][0], "fecha_hora": _iso(rows[0][1])} if rows else None

    def get_audit(self, page, page_size, param_type=DEFAULT_TYPE):
        t = SPECS[param_type].audit_table
        total = self._all("SELECT COUNT(*) FROM %s" % t)[0][0]
        rows = self._all("SELECT ID_AUDITORIA, FECHA_HORA, USUARIO, RESULTADO, NOMBRE_ARCHIVO, REGISTROS_NUEVOS, "
                         "REGISTROS_ANTERIORES, DETALLE FROM %s ORDER BY ID_AUDITORIA DESC OFFSET ? ROWS FETCH NEXT ? ROWS ONLY" % t,
                         ((page - 1) * page_size, page_size))
        return [{"id": r[0], "fecha_hora": _iso(r[1]), "usuario": r[2], "resultado": r[3], "nombre_archivo": r[4],
                 "registros_nuevos": r[5], "registros_anteriores": r[6], "detalle": r[7]} for r in rows], total

    def update_record(self, key, changes, user, param_type=DEFAULT_TYPE):
        spec = SPECS[param_type]
        payload = json.dumps({"CLAVE": {f.upper(): _to_sql(spec.col(f), v) for f, v in key.items()},
                              "CAMBIOS": {f.upper(): _to_sql(spec.col(f), v) for f, v in changes.items()}})
        try:
            with self._connect() as cn:
                row = cn.cursor().execute("EXEC %s @JSON=?, @USUARIO=?" % spec.sp_update, (payload, user)).fetchone()
        except Exception as exc:  # el SP hizo ROLLBACK; 50020 = registro inexistente
            if "50020" in str(exc):
                raise RecordNotFound(str(exc))
            raise RepositoryError(str(exc))
        return {"fecha_cargue": _iso(row[0]), "usuario_cargue": user, **changes, **key}


SqlServerOpexViviendaRepository = SqlServerParamRepository  # nombre del piloto
