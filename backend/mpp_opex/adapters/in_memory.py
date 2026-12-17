"""Adaptador en memoria: base simulada del sandbox y de las pruebas. Datos de apoyo FICTICIOS (iguales a los de
db/sql/*_tablas_apoyo*.sql). El reemplazo es atomico: se arma la lista nueva y se intercambia de una vez.
Guarda datos y auditoria POR tipo de parametro (como una tabla y una auditoria por parametro)."""
import threading
from datetime import datetime, timezone

from ..domain import Catalogs, sort_key
from ..ports import DEFAULT_TYPE, ParamRepository, RecordNotFound, RepositoryError
from ..specs import CATALOGS, SEED_PLAZOS, SPECS

SEED_SEGMENTOS = list(CATALOGS["segmentos"][2])
SEED_LINEAS = list(CATALOGS["lineas"][2])


def _now():
    return datetime.now(timezone.utc).replace(microsecond=0)


def iso(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


class InMemoryParamRepository(ParamRepository):
    def __init__(self, segmentos=None, lineas=None, plazos=None, clock=_now, **catalogs):
        self.segmentos = list(SEED_SEGMENTOS if segmentos is None else segmentos)
        self.lineas = list(SEED_LINEAS if lineas is None else lineas)
        self.plazos = {k: list(v) for k, v in (SEED_PLAZOS if plazos is None else plazos).items()}
        self.catalogs = {k: list(v[2]) for k, v in CATALOGS.items() if k not in ("segmentos", "lineas")}
        self.catalogs.update({k: list(v) for k, v in catalogs.items()})
        self.clock = clock
        self._data, self._audit = {}, {}
        self._lock = threading.Lock()
        self.fail_on_replace = False  # solo para pruebas: simula una caida a mitad del cargue

    def reset(self):
        with self._lock:
            self._data, self._audit = {}, {}

    def get_catalogs(self, producto):
        extra = {k: list(v) for k, v in self.catalogs.items()}
        extra["plazos_por_producto"] = {k: list(v) for k, v in self.plazos.items()}
        return Catalogs(list(self.segmentos), list(self.lineas), set(self.plazos.get(producto, [])), extra)

    def replace_all(self, records, user, file_name, param_type=DEFAULT_TYPE):
        with self._lock:
            now = self.clock()
            new = [dict(r, fecha_cargue=iso(now), usuario_cargue=user) for r in records]
            if self.fail_on_replace:
                raise RepositoryError("fallo simulado")  # antes de tocar los datos: todo o nada
            replaced = len(self._data.get(param_type, []))
            self._data[param_type] = new
            self._audit.setdefault(param_type, []).append(
                {"fecha_hora": iso(now), "usuario": user, "resultado": "EXITOSO",
                 "nombre_archivo": file_name, "registros_nuevos": len(new),
                 "registros_anteriores": replaced, "detalle": None})
            return {"loaded": len(new), "replaced": replaced, "fecha_hora": iso(now)}

    def log_rejection(self, user, file_name, detail, param_type=DEFAULT_TYPE):
        with self._lock:
            self._audit.setdefault(param_type, []).append(
                {"fecha_hora": iso(self.clock()), "usuario": user, "resultado": "RECHAZADO",
                 "nombre_archivo": file_name, "registros_nuevos": None,
                 "registros_anteriores": None, "detalle": (detail or "")[:2000]})

    def query(self, filters, page, page_size, param_type=DEFAULT_TYPE):
        spec = SPECS[param_type]
        with self._lock:
            rows = list(self._data.get(param_type, []))
        for f, v in filters.items():
            if v is None:
                continue
            if spec.col(f).kind == "catalog":
                rows = [r for r in rows if v.casefold() in r[f].casefold()]
            else:
                rows = [r for r in rows if r[f] == v]
        rows.sort(key=lambda r: sort_key(spec, r))
        start = (page - 1) * page_size
        return [dict(r) for r in rows[start:start + page_size]], len(rows)

    def get_last_load(self, param_type=DEFAULT_TYPE):
        with self._lock:
            ok = [a for a in self._audit.get(param_type, []) if a["resultado"] in ("EXITOSO", "EDICION")]
            return {"usuario": ok[-1]["usuario"], "fecha_hora": ok[-1]["fecha_hora"]} if ok else None

    def get_audit(self, page, page_size, param_type=DEFAULT_TYPE):
        with self._lock:
            rows = [dict(a, id=i + 1) for i, a in enumerate(self._audit.get(param_type, []))][::-1]
        start = (page - 1) * page_size
        return rows[start:start + page_size], len(rows)

    def update_record(self, key, changes, user, param_type=DEFAULT_TYPE):
        spec = SPECS[param_type]
        with self._lock:
            target = next((r for r in self._data.get(param_type, [])
                           if all((r[f].casefold() == key[f].casefold()) if isinstance(r[f], str) else r[f] == key[f]
                                  for f in spec.key_fields)), None)
            if target is None:
                raise RecordNotFound("El registro no existe")
            now = self.clock()
            detail = "; ".join("%s: %s -> %s" % (f, target[f], v) for f, v in changes.items())
            target.update(changes, fecha_cargue=iso(now), usuario_cargue=user)
            self._audit.setdefault(param_type, []).append(
                {"fecha_hora": iso(now), "usuario": user, "resultado": "EDICION", "nombre_archivo": None,
                 "registros_nuevos": None, "registros_anteriores": None, "detalle": detail})
            return dict(target)


InMemoryOpexViviendaRepository = InMemoryParamRepository  # nombre del piloto
