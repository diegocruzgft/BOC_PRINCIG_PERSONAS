"""Adaptador en memoria (sandbox y pruebas), generico para cualquier TableSpec. Datos FICTICIOS iguales a los de
db/sql/1x_*.sql. Cada operacion es atomica bajo un candado (equivalente a la transaccion del SP_CRUD_*)."""
import json
import threading
from datetime import datetime, timezone

from .. import config
from ..domain import AdminError, NotFound, dup_key
from ..ports import AdminTableRepository

SEEDS = {
    "estamentos": ["ESTAMENTO FICTICIO %s" % c for c in "ABCDEFGHIJKL"],
    "seguros_vivienda": ["SEGURO FICTICIO %s" % c for c in "ABCDEFGHIJK"],
}
SEED_INACTIVE = {"seguros_vivienda": {"SEGURO FICTICIO K"}}  # uno Inactivo para ver que el catalogo no lo ofrece
# Ids de estamentos "usados" en las tablas de aprobacion ficticias del sandbox (por nombre de tabla)
SEED_USAGE = {"estamentos": {"TBL_APROB_ESTABLECIMIENTO": {1, 2}, "TBL_APROB_ESTAMENTO_ESPECIALES": {2, 3}}}


def _now():
    return datetime.now(timezone.utc).replace(microsecond=0)


def iso(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


class InMemoryAdminRepository(AdminTableRepository):
    def __init__(self, spec, seed=True, usage=None, clock=_now):
        self.spec, self.clock = spec, clock
        self._lock = threading.Lock()
        self._rows, self._audit, self._next = [], [], 1
        # uso por tabla de aprobacion: {nombre_tabla: set(ids)}. Solo sandbox; en la base real son las tablas reales.
        self.usage = {t: set() for t in spec.usage_tables}
        self.dependents = []  # filas de tablas hijas (p. ej. Tipo Seguro de VIV_024); solo para verificar que se conservan
        self._seed_default = seed
        self._init_data(usage)

    def _init_data(self, usage):
        self._rows, self._audit, self._next = [], [], 1
        if self._seed_default:
            for desc in SEEDS.get(self.spec.key, []):
                est = "Inactivo" if desc in SEED_INACTIVE.get(self.spec.key, ()) else "Activo"
                self._insert({"descripcion": desc, **({"estado": est} if self.spec.has_estado else {})}, "carga.inicial", audit=False)
            seed_usage = SEED_USAGE.get(self.spec.key, {})
            for t in self.spec.usage_tables:
                self.usage[t] = set(seed_usage.get(t, set()))
        if usage:
            for t, ids in usage.items():
                self.usage[t] = set(ids)

    def reset(self):
        with self._lock:
            self.usage = {t: set() for t in self.spec.usage_tables}
            self.dependents = []
            self._init_data(None)

    # --- soporte -----------------------------------------------------------------------------------------------
    def _public(self, r):
        return dict(r)

    def _find(self, id_):
        return next((r for r in self._rows if r["id"] == id_), None)

    def _check_dup(self, desc, exclude_id=None):
        k = dup_key(desc)
        if any(dup_key(r["descripcion"]) == k and r["id"] != exclude_id for r in self._rows):
            raise AdminError(409, "DUPLICADO", self.spec.dup_message.format(desc=desc.strip()), "descripcion")

    def _log(self, user, op, id_, old, new):
        self._audit.append({"fecha_hora": iso(self.clock()), "usuario": user, "operacion": op, "id_registro": id_,
                            "valor_anterior": json.dumps(old, ensure_ascii=False) if old else None,
                            "valor_nuevo": json.dumps(new, ensure_ascii=False) if new else None})

    def _insert(self, record, user, audit=True):
        self._check_dup(record["descripcion"])
        now = iso(self.clock())
        row = dict(record, id=self._next, usuario_actualizacion=user, fecha_actualizacion=now)
        self._next += 1
        self._rows.append(row)
        if audit:
            self._log(user, "CREAR", row["id"], None, row)
        return self._public(row)

    # --- puerto ------------------------------------------------------------------------------------------------
    def list(self, filters, page, page_size):
        with self._lock:
            rows = list(self._rows)
        text = filters.get("descripcion")
        if text:
            cs = config.FLAGS["SEARCH_CASE_SENSITIVE"]
            rows = [r for r in rows if (text in r["descripcion"] if cs else text.casefold() in r["descripcion"].casefold())]
        if filters.get("estado"):
            rows = [r for r in rows if r.get("estado") == filters["estado"]]
        rows.sort(key=lambda r: r["id"])
        start = (page - 1) * page_size
        return [self._public(r) for r in rows[start:start + page_size]], len(rows)

    def get(self, id_):
        with self._lock:
            r = self._find(id_)
            return self._public(r) if r else None

    def create(self, record, user):
        with self._lock:
            return self._insert(record, user)

    def update(self, id_, record, user):
        with self._lock:
            row = self._find(id_)
            if not row:
                raise NotFound(id_)
            self._check_dup(record["descripcion"], exclude_id=id_)
            old = dict(row)
            row.update(record, usuario_actualizacion=user, fecha_actualizacion=iso(self.clock()))
            self._log(user, "EDITAR", id_, old, row)
            return self._public(row)

    def delete(self, id_, user):
        with self._lock:
            row = self._find(id_)
            if not row:
                raise NotFound(id_)
            if not self.spec.deletable:
                raise AdminError(405, "SIN_BORRADO", "Esta tabla no permite borrado: use el Estado Inactivo")
            if config.FLAGS["ESTAMENTO_BLOCK_DELETE_IF_IN_USE"] and any(id_ in ids for ids in self.usage.values()):
                raise AdminError(409, "EN_USO", self.spec.in_use_message)
            self._rows.remove(row)
            self._log(user, "ELIMINAR", id_, row, None)
            return {"id": id_, "eliminado": True}

    def catalog(self):
        with self._lock:
            rows = sorted(self._rows, key=lambda r: r["id"])
        if self.spec.has_estado and config.FLAGS["SEGURO_CATALOG_ONLY_ACTIVE"]:
            rows = [r for r in rows if r["estado"] == "Activo"]   # S023-3 (por confirmar)
        return [{"id": r["id"], "descripcion": r["descripcion"]} for r in rows]

    def audit(self, page, page_size):
        with self._lock:
            rows = [dict(a, id=i + 1) for i, a in enumerate(self._audit)][::-1]
        start = (page - 1) * page_size
        return rows[start:start + page_size], len(rows)
