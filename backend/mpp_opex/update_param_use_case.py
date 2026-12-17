"""Caso de uso de EDICION MANUAL de un registro existente (solo parametros con spec.editable; hoy VIV_014 CA6).
S014-2: solo actualiza el valor de registros existentes; no crea ni elimina. La llave identifica el registro y no se edita.
Mismas validaciones que el cargue (rango, 4 decimales) y trazabilidad: auditoria 'EDICION' y ultima actualizacion con usuario,
fecha y hora. Devuelve (status_http, dict_json)."""
import logging

from . import config
from .domain import err, format_value, norm, parse_bool, parse_int_col, parse_opex, parse_pct
from .ports import RecordNotFound, RepositoryError
from .specs import SPECS

log = logging.getLogger(__name__)


class UpdateParamUseCase:
    def __init__(self, repository, spec=None):
        self.repo = repository
        self.spec = spec or SPECS[config.PARAM_TYPE]

    def execute(self, key, changes, user):
        spec = self.spec
        if not spec.editable:
            return 405, {"error": "Este parametro no permite edicion manual: se actualiza solo con un nuevo Excel"}
        if not isinstance(key, dict) or not isinstance(changes, dict) or not changes:
            return 400, {"error": "Se espera {clave: {...}, cambios: {...}} con al menos un cambio"}
        noed = [f for f in changes if f not in spec.editable]
        if noed:
            return 400, {"error": "Campo no editable: %s (solo se editan %s; la llave no se modifica y no se crean registros a mano)"
                                  % (", ".join(noed), ", ".join(spec.editable))}
        errors, key_ok, changes_ok = [], {}, {}
        for f in spec.key_fields:
            c = spec.col(f)
            if key.get(f) is None or str(key.get(f)).strip() == "":
                errors.append(err("VALOR_AUSENTE", "Falta el campo de la llave '%s'" % c.name, columna=c.name))
                continue
            v, e = self._parse(c, key[f])
            if e:
                errors.append(err("VALOR_INVALIDO", "'%s' %s" % (c.name, e), columna=c.name))
            else:
                key_ok[f] = v
        for f, raw in changes.items():
            c = spec.col(f)
            v, e = (None, "es obligatorio") if raw is None or str(raw).strip() == "" else self._parse(c, raw)
            if e:
                errors.append(err("VALOR_INVALIDO", "'%s' %s" % (c.name, e), columna=c.name))
            else:
                changes_ok[f] = v
        if errors:
            return 422, {"ok": False, "errores": errors}
        try:
            rec = self.repo.update_record(key_ok, changes_ok, user, param_type=spec.param_type)
        except RecordNotFound:
            return 404, {"error": "El registro no existe: la edicion manual solo actualiza registros existentes (no crea ni elimina)"}
        except RepositoryError as exc:
            log.error("Fallo de repositorio en edicion: %s", exc)
            return 500, {"error": "No se pudo guardar la edicion; no se modifico la informacion"}
        return 200, {"ok": True, "registro": {c.field: format_value(c, rec[c.field]) if c.kind in ("pct", "pct_points", "bool") else rec[c.field]
                                               for c in spec.columns},
                     "ultima_actualizacion": self.repo.get_last_load(param_type=spec.param_type)}

    @staticmethod
    def _parse(c, raw):
        if c.kind == "catalog":
            return norm(raw), None
        if c.kind == "int":
            return parse_int_col(raw, c)
        if c.kind == "bool":
            return parse_bool(raw)
        if c.kind == "pct":
            return parse_pct(raw, c.lo, c.hi, c.round4)
        return parse_opex(raw)
