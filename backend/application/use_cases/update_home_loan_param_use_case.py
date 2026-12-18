"""Caso de uso BASE de EDICION MANUAL de un registro existente (solo parametros con edicion; hoy VIV_014 CA6).
S014-2: solo actualiza el valor de registros existentes; no crea ni elimina. La llave identifica el registro y no se edita.
Mismas validaciones que el cargue (rango, 4 decimales) y trazabilidad: auditoria 'EDICION' y ultima actualizacion con usuario,
fecha y hora. Devuelve (status_http, dict_json). Sin SQL."""
import dataclasses
import logging

from application.use_cases.load_home_loan_params_use_case import format_value, iso
from domain.exceptions import RecordNotFound, RepositoryError
from utils.value_parsers import err, norm, parse_bool, parse_int_col, parse_pct, parse_pct_points

log = logging.getLogger(__name__)


class UpdateHomeLoanParamUseCase:
    COLUMNS = ()    # las mismas del caso de uso de cargue del parametro
    EDITABLE = ()   # atributos editables a mano

    def __init__(self, repository):
        self.repo = repository

    @classmethod
    def column(cls, attr):
        return next(c for c in cls.COLUMNS if c.attr == attr)

    def execute(self, key, changes, user):
        if not self.EDITABLE:
            return 405, {"error": "Este parametro no permite edicion manual: se actualiza solo con un nuevo Excel"}
        if not isinstance(key, dict) or not isinstance(changes, dict) or not changes:
            return 400, {"error": "Se espera {clave: {...}, cambios: {...}} con al menos un cambio"}
        noed = [a for a in changes if a not in self.EDITABLE]
        if noed:
            return 400, {"error": "Campo no editable: %s (solo se editan %s; la llave no se modifica y no se crean registros a mano)"
                                  % (", ".join(noed), ", ".join(self.EDITABLE))}
        errors, key_ok, changes_ok = [], {}, {}
        for c in (c for c in self.COLUMNS if c.key):
            if key.get(c.attr) is None or str(key.get(c.attr)).strip() == "":
                errors.append(err("VALOR_AUSENTE", "Falta el campo de la llave '%s'" % c.header, columna=c.header))
                continue
            v, e = self._parse(c, key[c.attr])
            if e:
                errors.append(err("VALOR_INVALIDO", "'%s' %s" % (c.header, e), columna=c.header))
            else:
                key_ok[c.attr] = v
        for attr, raw in changes.items():
            c = self.column(attr)
            v, e = (None, "es obligatorio") if raw is None or str(raw).strip() == "" else self._parse(c, raw)
            if e:
                errors.append(err("VALOR_INVALIDO", "'%s' %s" % (c.header, e), columna=c.header))
            else:
                changes_ok[attr] = v
        if errors:
            return 422, {"ok": False, "errores": errors}
        try:
            entity = self.repo.update_record(key_ok, changes_ok, user)
        except RecordNotFound:
            return 404, {"error": "El registro no existe: la edicion manual solo actualiza registros existentes (no crea ni elimina)"}
        except RepositoryError as exc:
            log.error("Fallo de repositorio en edicion: %s", exc)
            return 500, {"error": "No se pudo guardar la edicion; no se modifico la informacion"}
        rec = dataclasses.asdict(entity)
        last = self.repo.get_last_load()
        return 200, {"ok": True,
                     "registro": {c.attr: format_value(c, rec[c.attr]) if c.kind in ("pct", "pct_points", "bool") else rec[c.attr]
                                  for c in self.COLUMNS},
                     "ultima_actualizacion": {"usuario": last.usuario, "fecha_hora": iso(last.fecha_hora)} if last else None}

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
        return parse_pct_points(raw)
