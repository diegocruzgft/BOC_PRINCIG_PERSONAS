"""TO_115: adaptadores de la tabla administrable Segmento especial. En memoria (sandbox, datos FICTICIOS) y SQL Server
(ESCRITO, NO EJECUTADO). Orden alfabetico ascendente por Descripcion."""
import threading
import unicodedata

from .. import config, paging
from ..ports import SpecialSegmentsRepository

SEED = ["Segmento Zeta (ficticio)", "alfa ficticio", "Álamo ficticio", "Beta ficticio", "segmento beta 2 (ficticio)",
        "Gamma ficticio", "Épsilon ficticio", "delta ficticio"]  # insertados sin orden, a proposito


def alpha_key(text):
    """Orden alfabetico sin distinguir mayusculas ni tildes (aproxima la colacion espanola de SQL Server, por confirmar)."""
    base = "".join(c for c in unicodedata.normalize("NFD", text) if unicodedata.category(c) != "Mn")
    return base.casefold()


KEYS = {"descripcion": lambda r: (alpha_key(r["descripcion"]), r["descripcion"]), "id": lambda r: r["id"]}
DEFAULT_ORDER = ("descripcion", "id")


class InMemorySpecialSegmentsRepository(SpecialSegmentsRepository):
    def __init__(self, seed=None):
        self._lock = threading.Lock()
        self._seed = list(SEED if seed is None else seed)
        self.reset()

    def reset(self):
        with self._lock:
            self._rows = [{"id": 100 + i, "descripcion": d} for i, d in enumerate(self._seed, 1)]

    def add(self, descripcion):  # ayuda de pruebas; el CRUD real (SP_CRUD_SEGMENTOS_ESPECIALES) no cambia
        with self._lock:
            self._rows.append({"id": max([r["id"] for r in self._rows] or [99]) + 1, "descripcion": descripcion})

    def query(self, description_filter, req):
        with self._lock:
            rows = list(self._rows)
        if description_filter:
            rows = [r for r in rows if description_filter.casefold() in r["descripcion"].casefold()]
        items, total = paging.paginate_in_memory(rows, req, KEYS, DEFAULT_ORDER)
        return [dict(r) for r in items], total

    def list_all(self):
        with self._lock:
            rows = list(self._rows)
        return [dict(r) for r in sorted(rows, key=lambda r: tuple(KEYS[f](r) for f in DEFAULT_ORDER))]


class SqlServerSpecialSegmentsRepository(SpecialSegmentsRepository):
    COLUMNS = {"descripcion": "DESCRIPCION", "id": "ID_SEGMENTO_ESPECIAL"}

    def __init__(self, connect=None):
        from .sql_server import SqlServerOpexViviendaRepository, _like
        self._like = _like
        self._connect = connect or SqlServerOpexViviendaRepository._default_connect

    def _all(self, sql, params=()):
        with self._connect() as cn:
            return cn.cursor().execute(sql, params).fetchall()

    def query(self, description_filter, req):
        view = config.SPECIAL_SEGMENTS_VIEW
        w, params = "", []
        if description_filter:
            w, params = " WHERE DESCRIPCION LIKE ? ESCAPE '\\'", [self._like(description_filter)]
        total = self._all("SELECT COUNT(*) FROM %s%s" % (view, w), params)[0][0]
        order = paging.sql_order_by(req, self.COLUMNS, DEFAULT_ORDER)
        rows = self._all("SELECT ID_SEGMENTO_ESPECIAL, DESCRIPCION FROM %s%s %s OFFSET ? ROWS FETCH NEXT ? ROWS ONLY"
                         % (view, w, order), params + [(req.page - 1) * req.size, req.size])
        return [{"id": r[0], "descripcion": r[1]} for r in rows], total

    def list_all(self):
        rows = self._all("SELECT ID_SEGMENTO_ESPECIAL, DESCRIPCION FROM %s ORDER BY DESCRIPCION ASC, ID_SEGMENTO_ESPECIAL ASC"
                         % config.SPECIAL_SEGMENTS_VIEW)
        return [{"id": r[0], "descripcion": r[1]} for r in rows]
