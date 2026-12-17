"""Adaptador en memoria: base simulada del sandbox y de las pruebas. Datos de apoyo FICTICIOS (iguales a los de
db/sql/01_tablas_apoyo.sql). El reemplazo es atomico: se arma la lista nueva y se intercambia de una vez."""
import threading
from datetime import datetime, timezone

from .. import paging
from ..domain import Catalogs
from ..ports import OpexViviendaRepository, RepositoryError

SEED_SEGMENTOS = ["SEG_FICTICIO_A", "SEG_FICTICIO_B", "SEG_FICTICIO_C"]
SEED_LINEAS = ["LINEA_FICTICIA_1", "LINEA_FICTICIA_2"]
SEED_PLAZOS = {"VIVIENDA": [60, 120, 180, 240]}


def _now():
    return datetime.now(timezone.utc).replace(microsecond=0)


def iso(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


class InMemoryOpexViviendaRepository(OpexViviendaRepository):
    def __init__(self, segmentos=None, lineas=None, plazos=None, clock=_now):
        self.segmentos = list(SEED_SEGMENTOS if segmentos is None else segmentos)
        self.lineas = list(SEED_LINEAS if lineas is None else lineas)
        self.plazos = {k: list(v) for k, v in (SEED_PLAZOS if plazos is None else plazos).items()}
        self.clock = clock
        self._data, self._audit = [], []
        self._lock = threading.Lock()
        self.fail_on_replace = False  # solo para pruebas: simula una caida a mitad del cargue

    def reset(self):
        with self._lock:
            self._data, self._audit = [], []

    def get_catalogs(self, producto):
        return Catalogs(list(self.segmentos), list(self.lineas), set(self.plazos.get(producto, [])))

    def replace_all(self, records, user, file_name):
        with self._lock:
            now = self.clock()
            new = [dict(r, fecha_cargue=iso(now), usuario_cargue=user) for r in records]
            if self.fail_on_replace:
                raise RepositoryError("fallo simulado")  # antes de tocar _data: todo o nada
            replaced = len(self._data)
            self._data = new
            self._audit.append({"fecha_hora": iso(now), "usuario": user, "resultado": "EXITOSO",
                                "nombre_archivo": file_name, "registros_nuevos": len(new),
                                "registros_anteriores": replaced, "detalle": None})
            return {"loaded": len(new), "replaced": replaced, "fecha_hora": iso(now)}

    def log_rejection(self, user, file_name, detail):
        with self._lock:
            self._audit.append({"fecha_hora": iso(self.clock()), "usuario": user, "resultado": "RECHAZADO",
                                "nombre_archivo": file_name, "registros_nuevos": None,
                                "registros_anteriores": None, "detalle": (detail or "")[:2000]})

    KEYS = {"segmento": lambda r: r["segmento"].casefold(), "linea": lambda r: r["linea"].casefold(),
            "rango_plazo_inferior": lambda r: r["rango_plazo_inferior"],
            "rango_monto_inferior": lambda r: r["rango_monto_inferior"], "opex_ea": lambda r: r["opex_ea"]}
    DEFAULT_ORDER = ("segmento", "linea", "rango_plazo_inferior", "rango_monto_inferior")

    def query(self, filters, req=None):
        req = req or paging.PageRequest(1, 10000, "segmento", "asc")
        with self._lock:
            rows = list(self._data)
        for f in ("segmento", "linea"):
            if filters.get(f):
                rows = [r for r in rows if filters[f].casefold() in r[f].casefold()]
        for f in ("rango_plazo_inferior", "rango_monto_inferior"):
            if filters.get(f) is not None:
                rows = [r for r in rows if r[f] == filters[f]]
        items, total = paging.paginate_in_memory(rows, req, self.KEYS, self.DEFAULT_ORDER)
        return [dict(r) for r in items], total

    def get_last_load(self):
        with self._lock:
            ok = [a for a in self._audit if a["resultado"] == "EXITOSO"]
            return {"usuario": ok[-1]["usuario"], "fecha_hora": ok[-1]["fecha_hora"]} if ok else None

    def get_audit(self, page, page_size):
        with self._lock:
            rows = [dict(a, id=i + 1) for i, a in enumerate(self._audit)][::-1]
        start = (page - 1) * page_size
        return rows[start:start + page_size], len(rows)
