"""ParametersRepository: base comun de los repositorios genericos de parametros (generic_bulk_repository.py,
generic_single_table_repository.py, generic_crud_parameters_repository.py y OpexHomeLoanRepository, que los extienden).
MPP_002: aqui vive la paginacion del lado del servidor para TODAS las grillas: filtro, orden y pagina se resuelven en una consulta
parametrizada (COUNT + OFFSET/FETCH); las vistas no limitan filas. SOLO accede a datos: no valida negocio ni conoce HTTP.
Mapeo EXPLICITO columna fisica -> atributo del dominio (columns). ESCRITO Y NO EJECUTADO: no hay SQL Server ni pyodbc.
Conexion solo por variables de entorno (SQL_SERVER, SQL_DATABASE, SQL_USER, SQL_PASSWORD); sin secretos en el codigo."""
import unicodedata
from dataclasses import replace
from typing import List, Optional, Tuple

try:  # import protegido: el sandbox funciona sin pyodbc
    import pyodbc
except ImportError:  # pragma: no cover
    pyodbc = None

import config
from domain.entities.page_request import PageRequest
from domain.exceptions import InvalidRequest, RepositoryError


def like_pattern(text: str) -> str:
    """Patron LIKE 'contiene' con los comodines del usuario escapados (se usa con ESCAPE '\\')."""
    return "%" + text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_").replace("[", "\\[") + "%"


def alpha_key(text: str) -> str:
    """Orden alfabetico sin distinguir mayusculas ni tildes (aproxima la colacion espanola de SQL Server, por confirmar)."""
    base = "".join(c for c in unicodedata.normalize("NFD", text) if unicodedata.category(c) != "Mn")
    return base.casefold()


def _sort_value(value):
    return (alpha_key(value), value) if isinstance(value, str) else value


class ParametersRepository:
    def __init__(self, source: Optional[str] = None, entity=None, columns: tuple = (), default_order: tuple = (), connect=None):
        """source: vista de consulta; entity: clase del dominio; columns: ((columna fisica, atributo), ...);
        default_order: atributos del orden por defecto (tambien desempate)."""
        self.source, self.entity, self.columns, self.default_order = source, entity, tuple(columns), tuple(default_order)
        self._connect = connect or self._default_connect

    @staticmethod
    def _default_connect():
        if pyodbc is None:
            raise RepositoryError("pyodbc no esta instalado")
        cs = ("DRIVER={%s};SERVER=%s;DATABASE=%s;UID=%s;PWD=%s;TrustServerCertificate=yes"
              % (config.env("SQL_DRIVER", "ODBC Driver 18 for SQL Server"), config.env("SQL_SERVER"),
                 config.env("SQL_DATABASE"), config.env("SQL_USER"), config.env("SQL_PASSWORD")))
        return pyodbc.connect(cs, autocommit=True)  # los SP manejan su propia transaccion

    def _all(self, sql, params=()):
        with self._connect() as cn:
            return cn.cursor().execute(sql, params).fetchall()

    def _physical(self, attr: str) -> str:
        for col, name in self.columns:
            if name == attr:
                return col
        raise InvalidRequest("Campo no permitido: %r" % attr)  # lista blanca: evita inyeccion en WHERE/ORDER BY

    def _order_by(self, req: PageRequest) -> str:
        first = "%s %s" % (self._physical(req.sort), "DESC" if req.direction == "desc" else "ASC")
        rest = ["%s ASC" % self._physical(a) for a in self.default_order if a != req.sort]
        return "ORDER BY " + ", ".join([first] + rest)

    def get_page(self, filters: dict, req: PageRequest) -> Tuple[list, int]:
        """filters: atributo -> valor (None = sin filtro). Texto: contiene (LIKE parametrizado); otros tipos: igualdad.
        -> (entidades de la pagina, total con el filtro aplicado)."""
        where, params = [], []
        for attr, value in filters.items():
            if value is None:
                continue
            if isinstance(value, str):
                where.append("%s LIKE ? ESCAPE '\\'" % self._physical(attr))
                params.append(like_pattern(value))
            else:
                where.append("%s = ?" % self._physical(attr))
                params.append(value)
        w = (" WHERE " + " AND ".join(where)) if where else ""
        total = self._all("SELECT COUNT(*) FROM %s%s" % (self.source, w), params)[0][0]
        cols = ", ".join(col for col, _ in self.columns)
        rows = self._all("SELECT %s FROM %s%s %s OFFSET ? ROWS FETCH NEXT ? ROWS ONLY" % (cols, self.source, w, self._order_by(req)),
                         params + [(req.page - 1) * req.size, req.size])
        return [self.entity(**{attr: r[i] for i, (_, attr) in enumerate(self.columns)}) for r in rows], total

    def page_in_memory(self, rows: List, filters: dict, req: PageRequest) -> Tuple[list, int]:
        """Mismo contrato que get_page sobre una lista de entidades (la usan los dobles en memoria del sandbox y las pruebas).
        Orden estable: primero el orden por defecto (desempate) y luego el campo pedido."""
        self._physical(req.sort)
        rows = list(rows)
        for attr, value in filters.items():
            if value is None:
                continue
            if isinstance(value, str):
                rows = [r for r in rows if value.casefold() in getattr(r, attr).casefold()]
            else:
                rows = [r for r in rows if getattr(r, attr) == value]
        rest = [a for a in self.default_order if a != req.sort]
        rows.sort(key=lambda r: tuple(_sort_value(getattr(r, a)) for a in rest))
        rows.sort(key=lambda r: _sort_value(getattr(r, req.sort)), reverse=(req.direction == "desc"))
        start = (req.page - 1) * req.size
        return [replace(r) for r in rows[start:start + req.size]], len(rows)
