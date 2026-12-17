"""Adaptador SQL Server via pyodbc para tablas administrables. ESCRITO Y NO EJECUTADO: no hay SQL Server ni pyodbc aqui.
Conexion solo por variables de entorno (SQL_SERVER, SQL_DATABASE, SQL_USER, SQL_PASSWORD); sin secretos en el codigo.
El SP_CRUD_* lanza THROW con mensajes 'ERR_DUPLICADO', 'ERR_EN_USO', 'ERR_NO_ENCONTRADO' que se traducen aqui."""
import os

try:  # import protegido: el sandbox funciona sin pyodbc
    import pyodbc
except ImportError:  # pragma: no cover
    pyodbc = None

from .. import config
from ..domain import AdminError, NotFound, RepositoryError
from ..ports import AdminTableRepository


def _like(text):
    return "%" + text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_").replace("[", "\\[") + "%"


def _iso(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ") if dt else None


class SqlServerAdminRepository(AdminTableRepository):
    def __init__(self, spec, connect=None):
        self.spec = spec
        self._connect = connect or self._default_connect
        self._cols = ("ID, DESCRIPCION" + (", ESTADO" if spec.has_estado else "") + ", USUARIO_ACTUALIZACION, FECHA_ACTUALIZACION")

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

    def _row(self, r):
        d = {"id": r[0], "descripcion": r[1]}
        i = 2
        if self.spec.has_estado:
            d["estado"], i = r[2], 3
        d["usuario_actualizacion"], d["fecha_actualizacion"] = r[i], _iso(r[i + 1])
        return d

    def _call(self, accion, id_, record, user):
        try:
            with self._connect() as cn:
                return cn.cursor().execute(
                    "EXEC %s @ACCION=?, @ID=?, @DESCRIPCION=?, @ESTADO=?, @USUARIO=?" % self.spec.sp,
                    (accion, id_, (record or {}).get("descripcion"), (record or {}).get("estado"), user)).fetchone()
        except Exception as exc:
            msg = str(exc)
            if "ERR_DUPLICADO" in msg:
                raise AdminError(409, "DUPLICADO", self.spec.dup_message.format(desc=(record or {}).get("descripcion", "")), "descripcion")
            if "ERR_EN_USO" in msg:
                raise AdminError(409, "EN_USO", self.spec.in_use_message)
            if "ERR_NO_ENCONTRADO" in msg:
                raise NotFound(id_)
            raise RepositoryError(msg)  # el SP hizo ROLLBACK

    def list(self, filters, page, page_size):
        where, params = [], []
        if filters.get("descripcion"):
            where.append("DESCRIPCION LIKE ? ESCAPE '\\'")  # colacion CI por defecto; con SEARCH_CASE_SENSITIVE usar COLLATE ..._CS_AS
            params.append(_like(filters["descripcion"]))
        if filters.get("estado"):
            where.append("ESTADO = ?")
            params.append(filters["estado"])
        w = (" WHERE " + " AND ".join(where)) if where else ""
        total = self._all("SELECT COUNT(*) FROM %s%s" % (self.spec.view, w), params)[0][0]
        rows = self._all("SELECT %s FROM %s%s ORDER BY ID ASC OFFSET ? ROWS FETCH NEXT ? ROWS ONLY" % (self._cols, self.spec.view, w),
                         params + [(page - 1) * page_size, page_size])
        return [self._row(r) for r in rows], total

    def get(self, id_):
        rows = self._all("SELECT %s FROM %s WHERE ID = ?" % (self._cols, self.spec.view), (id_,))
        return self._row(rows[0]) if rows else None

    def create(self, record, user):
        return self._row(self._call("C", None, record, user))

    def update(self, id_, record, user):
        return self._row(self._call("U", id_, record, user))

    def delete(self, id_, user):
        self._call("D", id_, None, user)
        return {"id": id_, "eliminado": True}

    def catalog(self):
        where = " WHERE ESTADO = 'Activo'" if self.spec.has_estado and config.FLAGS.get("SEGURO_CATALOG_ONLY_ACTIVE") else ""
        return [{"id": r[0], "descripcion": r[1]} for r in
                self._all("SELECT ID, DESCRIPCION FROM %s%s ORDER BY ID" % (self.spec.view, where))]

    def audit(self, page, page_size):
        base = "FROM ADMMPP.TBL_AUDITORIA_ADMIN_TABLAS WHERE PARAMETRO = ?"
        total = self._all("SELECT COUNT(*) " + base, (self.spec.key,))[0][0]
        rows = self._all("SELECT ID_AUDITORIA, FECHA_HORA, USUARIO, OPERACION, ID_REGISTRO, VALOR_ANTERIOR, VALOR_NUEVO " + base +
                         " ORDER BY ID_AUDITORIA DESC OFFSET ? ROWS FETCH NEXT ? ROWS ONLY",
                         (self.spec.key, (page - 1) * page_size, page_size))
        return [{"id": r[0], "fecha_hora": _iso(r[1]), "usuario": r[2], "operacion": r[3], "id_registro": r[4],
                 "valor_anterior": r[5], "valor_nuevo": r[6]} for r in rows], total
