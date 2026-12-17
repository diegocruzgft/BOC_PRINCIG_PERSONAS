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


def seed_history_entries():
    """Historico FICTICIO y determinista para el sandbox: (param_type, producto, usuario, valor, fecha UTC).
    Incluye cargues cerca de la medianoche UTC para ver el cambio a hora de Colombia (UTC-5)."""
    out = []
    for i, (pt, productos) in enumerate(config.HISTORY_PARAMS_PRODUCTS.items()):
        for producto in productos:
            for k, (mes, dia, hora) in enumerate([(1, 15, 14), (2, 28, 3), (3, 2, 3), (3, 2, 12), (6, 30, 20), (9, 1, 4), (12, 10, 18)]):
                out.append((pt, producto, "usuario.ficticio%d" % (1 + (i + k) % 3), round(1.0 + 0.5 * i + 0.25 * k, 2),
                            datetime(2026, mes, dia, hora, 30, 0, tzinfo=timezone.utc)))
    return out


def _now():
    return datetime.now(timezone.utc).replace(microsecond=0)


def iso(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


class InMemoryOla4Repository(Ola4Repository):
    def __init__(self, catalogs=None, clock=_now, seed_history=False):
        self.catalogs = {k: list(v) for k, v in (SEED_CATALOGS if catalogs is None else catalogs).items()}
        self.clock = clock
        self._data, self._audit = {}, []
        self._values, self._seed_history = [], seed_history
        if seed_history:
            self._values = [self._value(*e) for e in seed_history_entries()]
        self._lock = threading.Lock()
        self.fail_on_replace = False  # solo pruebas: simula una caida a mitad del cargue

    def reset(self):
        with self._lock:
            self._data, self._audit = {}, []
            self._values = [self._value(*e) for e in seed_history_entries()] if self._seed_history else []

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

    @staticmethod
    def _value(param_type, producto, usuario, valor, fecha_utc):
        return {"param_type": param_type, "producto": producto, "usuario": usuario, "valor": valor, "fecha_utc": fecha_utc}

    def add_value(self, param_type, producto, usuario, valor, fecha_utc):
        with self._lock:
            self._values.append(self._value(param_type, producto, usuario, valor, fecha_utc))

    def get_values(self, param_type, desde_utc, hasta_utc):
        with self._lock:
            rows = [(i, v) for i, v in enumerate(self._values)
                    if v["param_type"] == param_type and desde_utc <= v["fecha_utc"] < hasta_utc]
        rows.sort(key=lambda iv: (iv[1]["fecha_utc"], iv[0]), reverse=True)  # mas reciente primero; empate: el ultimo registrado primero
        return [{k: v[k] for k in ("producto", "usuario", "fecha_utc", "valor")} for _, v in rows]
