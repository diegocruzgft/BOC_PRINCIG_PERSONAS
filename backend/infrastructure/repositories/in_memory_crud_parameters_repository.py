"""Base del doble de pruebas EN MEMORIA de las tablas administrables (sandbox y pruebas). Se mezcla con el repositorio real de
la entidad, p. ej. class InMemoryEstamentoRepository(InMemoryCrudParametersRepository, EstamentoRepository): implementa la
misma interfaz (get_all, get_by_id, get_catalog, exists_description_key, get_audit, create, update, delete) sin base de datos.
Cada operacion es atomica bajo un candado (equivale a la transaccion del SP_MERGE_*). Sin reglas de negocio: solo reproduce
lo que hacen la tabla y el SP (consecutivo, llave unica, auditoria). Datos FICTICIOS iguales a los de db/sql/1x_*.sql."""
import dataclasses
import json
import threading
from datetime import datetime, timezone

from domain.entities.parameters_administration.parameter_audit import ParameterAudit
from domain.exceptions import DuplicateKeyError, RecordNotFoundError, RepositoryError
from utils.parameter_presenter import to_public


def _now():
    return datetime.now(timezone.utc).replace(microsecond=0, tzinfo=None)


class InMemoryCrudParametersRepository:
    SEED = ()             # descripciones ficticias de arranque
    SEED_INACTIVE = ()    # subconjunto que nace Inactivo (solo tablas con Estado)
    DELETABLE = True      # el SP real lanza ERR_SIN_BORRADO si la tabla no admite borrado

    def __init__(self, seed=True, clock=_now):
        self.clock = clock
        self._lock = threading.Lock()
        self._seed_default = seed
        self._init_data()

    def _init_data(self):
        self._rows, self._audit, self._next = [], [], 1
        if self._seed_default:
            for desc in self.SEED:
                extra = {"estado": desc not in self.SEED_INACTIVE} if self.STATE_COLUMN else {}
                self._insert(self.ENTITY(descripcion=desc, descripcion_llave=self._llave(desc), **extra), "carga.inicial", audit=False)

    def reset(self):
        with self._lock:
            self._init_data()

    # --- soporte -----------------------------------------------------------------------------------------------
    @staticmethod
    def _llave(desc):
        return "".join(desc.split()).casefold()

    def _find(self, id_):
        return next((r for r in self._rows if r.id == id_), None)

    def _check_key(self, entity, exclude_id=None):
        # la llave la calcula el caso de uso; el doble solo hace cumplir la unicidad como el indice UQ_ del SP
        if any(r.descripcion_llave == entity.descripcion_llave and r.id != exclude_id for r in self._rows):
            raise DuplicateKeyError("ERR_DUPLICADO")

    def _log(self, user, op, id_, old, new):
        dump = lambda e: json.dumps(to_public(e), ensure_ascii=False) if e else None  # noqa: E731
        self._audit.append(ParameterAudit(fecha_hora=self.clock(), usuario=user, operacion=op, id_registro=id_,
                                          valor_anterior=dump(old), valor_nuevo=dump(new)))

    def _insert(self, entity, user, audit=True):
        self._check_key(entity)
        row = dataclasses.replace(entity, id=self._next, usuario_actualizacion=user, fecha_actualizacion=self.clock())
        self._next += 1
        self._rows.append(row)
        if audit:
            self._log(user, "CREAR", row.id, None, row)
        return dataclasses.replace(row)

    # --- interfaz del repositorio --------------------------------------------------------------------------------
    def get_all(self, descripcion, estado, case_sensitive, page, page_size):
        with self._lock:
            rows = list(self._rows)
        if descripcion:
            rows = [r for r in rows if (descripcion in r.descripcion if case_sensitive
                                        else descripcion.casefold() in r.descripcion.casefold())]
        if estado is not None and self.STATE_COLUMN:
            rows = [r for r in rows if r.estado == estado]
        rows.sort(key=lambda r: r.id)
        start = (page - 1) * page_size
        return [dataclasses.replace(r) for r in rows[start:start + page_size]], len(rows)

    def get_by_id(self, id_):
        with self._lock:
            r = self._find(id_)
            return dataclasses.replace(r) if r else None

    def get_catalog(self, only_active):
        with self._lock:
            rows = sorted(self._rows, key=lambda r: r.id)
        if only_active and self.STATE_COLUMN:
            rows = [r for r in rows if r.estado]
        return [dataclasses.replace(r) for r in rows]

    def exists_description_key(self, key, exclude_id):
        with self._lock:
            return any(r.descripcion_llave == key and r.id != exclude_id for r in self._rows)

    def get_audit(self, page, page_size):
        with self._lock:
            rows = [dataclasses.replace(a, id=i + 1) for i, a in enumerate(self._audit)][::-1]
        start = (page - 1) * page_size
        return rows[start:start + page_size], len(rows)

    def create(self, entity, user):
        with self._lock:
            return self._insert(entity, user)

    def update(self, entity, user):
        with self._lock:
            row = self._find(entity.id)
            if not row:
                raise RecordNotFoundError("ERR_NO_ENCONTRADO")
            self._check_key(entity, exclude_id=entity.id)
            old = dataclasses.replace(row)
            row.descripcion, row.descripcion_llave = entity.descripcion, entity.descripcion_llave
            if self.STATE_COLUMN:
                row.estado = entity.estado
            row.usuario_actualizacion, row.fecha_actualizacion = user, self.clock()
            self._log(user, "EDITAR", row.id, old, row)
            return dataclasses.replace(row)

    def delete(self, id_, user):
        with self._lock:
            if not self.DELETABLE:
                raise RepositoryError("ERR_SIN_BORRADO")
            row = self._find(id_)
            if not row:
                raise RecordNotFoundError("ERR_NO_ENCONTRADO")
            self._rows.remove(row)
            self._log(user, "ELIMINAR", id_, row, None)
