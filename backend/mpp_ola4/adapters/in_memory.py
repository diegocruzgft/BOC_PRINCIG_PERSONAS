"""Adaptador en memoria (sandbox y pruebas). Datos de catalogo FICTICIOS, iguales a db/sql_ola4/10_apoyo_ola4.sql.
Reemplazo atomico: se arma la lista nueva y se intercambia de una vez."""
import threading
from datetime import datetime, timezone

from .. import config
from ..ports import Ola4Repository, RepositoryError

SEED_CATALOGS = {
    "special_segments_admin": ["SEG_ESPECIAL_FICTICIO_1", "SEG_ESPECIAL_FICTICIO_2"],
    "segments_catalog": ["SEG_FICTICIO_A", "SEG_FICTICIO_B", "SEG_FICTICIO_C"],
    "destinations_catalog": ["DESTINO_FICTICIO_1", "DESTINO_FICTICIO_2", "DESTINO_FICTICIO_3"],
}


def _now():
    return datetime.now(timezone.utc).replace(microsecond=0)


def iso(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


class InMemoryOla4Repository(Ola4Repository):
    def __init__(self, catalogs=None, clock=_now):
        self.catalogs = {k: list(v) for k, v in (SEED_CATALOGS if catalogs is None else catalogs).items()}
        self.clock = clock
        self._data, self._audit = {}, []
        self._lock = threading.Lock()
        self.fail_on_replace = False  # solo pruebas: simula una caida a mitad del cargue

    def reset(self):
        with self._lock:
            self._data, self._audit = {}, []

    def get_catalog(self, name):
        return list(self.catalogs.get(name, []))

    def replace_all(self, param_type, records, user, file_name):
        with self._lock:
            now = self.clock()
            new = [dict(r, fecha_cargue=iso(now), usuario_cargue=user) for r in records]
            if self.fail_on_replace:
                raise RepositoryError("fallo simulado")  # antes de tocar _data: todo o nada
            replaced = len(self._data.get(param_type, []))
            self._data[param_type] = new
            self._audit.append({"param_type": param_type, "fecha_hora": iso(now), "usuario": user, "resultado": "EXITOSO",
                                "nombre_archivo": file_name, "registros_nuevos": len(new),
                                "registros_anteriores": replaced, "detalle": None})
            return {"loaded": len(new), "replaced": replaced, "fecha_hora": iso(now)}

    def log_rejection(self, param_type, user, file_name, detail):
        with self._lock:
            self._audit.append({"param_type": param_type, "fecha_hora": iso(self.clock()), "usuario": user,
                                "resultado": "RECHAZADO", "nombre_archivo": file_name, "registros_nuevos": None,
                                "registros_anteriores": None, "detalle": (detail or "")[:2000]})

    def query(self, param_type, filters, page, page_size):
        cfg = config.PARAMS[param_type]
        with self._lock:
            rows = list(self._data.get(param_type, []))
        for f in cfg["filter_fields"]:
            if filters.get(f):
                rows = [r for r in rows if filters[f].casefold() in str(r[f]).casefold()]
        # sorted() es estable: con llaves iguales se conserva el orden de cargue
        rows = sorted(rows, key=lambda r: tuple(str(r[f]).casefold() for f in cfg["sort_fields"]))
        start = (page - 1) * page_size
        return [dict(r) for r in rows[start:start + page_size]], len(rows)

    def get_last_load(self, param_type):
        with self._lock:
            ok = [a for a in self._audit if a["resultado"] == "EXITOSO" and a["param_type"] == param_type]
            return {"usuario": ok[-1]["usuario"], "fecha_hora": ok[-1]["fecha_hora"]} if ok else None

    def audit_rows(self, param_type):
        with self._lock:
            return [dict(a) for a in self._audit if a["param_type"] == param_type]
