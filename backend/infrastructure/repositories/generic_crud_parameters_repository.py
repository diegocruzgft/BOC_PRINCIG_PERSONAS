"""GenericCrudParametersRepository: LECTURAS genericas (vista, auditoria, existencia de llave) de las tablas administrables.
SOLO accede a datos: sin reglas de negocio, sin HTTP, sin casos de uso. Devuelve entidades de dominio.
Componente REAL de mismo nombre (no esta en este repo): aqui es un sustituto minimo; ver docs/CAMBIOS_POR_CAPA.md para lo
que hay que verificar/extender en el real. ESCRITO Y NO EJECUTADO: no hay SQL Server ni pyodbc en el entorno de construccion.
Conexion solo por variables de entorno (SQL_SERVER, SQL_DATABASE, SQL_USER, SQL_PASSWORD); sin secretos en el codigo.
Consultas parametrizadas; mapeo EXPLICITO columna fisica -> atributo (COLUMNS de cada subclase). Cada entidad define una
subclase (EstamentoRepository, HomeLoanInsuranceRepository) que solo declara VIEW, COLUMNS, AUDIT_KEY, etc."""
from typing import List, Optional, Tuple

try:  # import protegido: el sandbox funciona sin pyodbc
    import pyodbc
except ImportError:  # pragma: no cover
    pyodbc = None

import config
from domain.entities.parameters_administration.parameter_audit import ParameterAudit
from domain.exceptions import RepositoryError

_AUDIT_COLUMNS = (("NUM_ID_AUDITORIA", "id"), ("DTM_FECHA_HORA", "fecha_hora"), ("STR_USUARIO", "usuario"),
                  ("STR_OPERACION", "operacion"), ("NUM_ID_REGISTRO", "id_registro"),
                  ("LOB_VALOR_ANTERIOR", "valor_anterior"), ("LOB_VALOR_NUEVO", "valor_nuevo"))


def _like(text):
    return "%" + text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_").replace("[", "\\[") + "%"


class GenericCrudParametersRepository:
    ENTITY = None                 # clase de dominio que devuelve
    VIEW = ""                     # ADMMPP_PR.VW_...
    COLUMNS = ()                  # ((columna fisica, atributo), ...) en el orden del SELECT; la primera es el ID
    ID_COLUMN = ""
    DESCRIPTION_COLUMN = "STR_DESCRIPCION"
    KEY_COLUMN = "STR_DESCRIPCION_LLAVE"
    STATE_COLUMN = None           # BLN_ESTADO si la tabla tiene Estado
    AUDIT_KEY = ""                # valor de STR_PARAMETRO en la auditoria
    AUDIT_TABLE = "ADMMPP.TBL_AUDITORIA_ADMIN_TABLAS"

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

    def _select(self):
        return ", ".join(col for col, _ in self.COLUMNS)

    def _entity(self, row):
        return self.ENTITY(**{attr: value for (_, attr), value in zip(self.COLUMNS, row)})

    def get_all(self, descripcion: Optional[str], estado: Optional[bool], case_sensitive: bool,
                page: int, page_size: int) -> Tuple[list, int]:
        """Orden por ID ascendente. descripcion: contiene. -> (entidades de la pagina, total)."""
        where, params = [], []
        if descripcion:
            collate = " COLLATE Latin1_General_CS_AS" if case_sensitive else ""
            where.append("%s%s LIKE ? ESCAPE '\\'" % (self.DESCRIPTION_COLUMN, collate))
            params.append(_like(descripcion))
        if estado is not None and self.STATE_COLUMN:
            where.append("%s = ?" % self.STATE_COLUMN)
            params.append(1 if estado else 0)
        w = (" WHERE " + " AND ".join(where)) if where else ""
        total = self._all("SELECT COUNT(*) FROM %s%s" % (self.VIEW, w), params)[0][0]
        rows = self._all("SELECT %s FROM %s%s ORDER BY %s ASC OFFSET ? ROWS FETCH NEXT ? ROWS ONLY"
                         % (self._select(), self.VIEW, w, self.ID_COLUMN), params + [(page - 1) * page_size, page_size])
        return [self._entity(r) for r in rows], total

    def get_by_id(self, id_: int):
        rows = self._all("SELECT %s FROM %s WHERE %s = ?" % (self._select(), self.VIEW, self.ID_COLUMN), (id_,))
        return self._entity(rows[0]) if rows else None

    def get_catalog(self, only_active: bool) -> list:
        """Opciones para otros parametros (catalog_father). only_active solo aplica si la tabla tiene Estado."""
        where = " WHERE %s = 1" % self.STATE_COLUMN if (only_active and self.STATE_COLUMN) else ""
        rows = self._all("SELECT %s FROM %s%s ORDER BY %s" % (self._select(), self.VIEW, where, self.ID_COLUMN))
        return [self._entity(r) for r in rows]

    def exists_description_key(self, key: str, exclude_id: Optional[int]) -> bool:
        """True si ya hay un registro con esa llave de unicidad (la llave la calcula el caso de uso)."""
        sql = "SELECT COUNT(*) FROM %s WHERE %s = ?" % (self.VIEW, self.KEY_COLUMN)
        params = [key]
        if exclude_id is not None:
            sql += " AND %s <> ?" % self.ID_COLUMN
            params.append(exclude_id)
        return self._all(sql, params)[0][0] > 0

    def get_audit(self, page: int, page_size: int) -> Tuple[List[ParameterAudit], int]:
        """Mas reciente primero."""
        base = "FROM %s WHERE STR_PARAMETRO = ?" % self.AUDIT_TABLE
        total = self._all("SELECT COUNT(*) " + base, (self.AUDIT_KEY,))[0][0]
        cols = ", ".join(c for c, _ in _AUDIT_COLUMNS)
        rows = self._all("SELECT " + cols + " " + base + " ORDER BY NUM_ID_AUDITORIA DESC OFFSET ? ROWS FETCH NEXT ? ROWS ONLY",
                         (self.AUDIT_KEY, (page - 1) * page_size, page_size))
        return [ParameterAudit(**{attr: v for (_, attr), v in zip(_AUDIT_COLUMNS, r)}) for r in rows], total
