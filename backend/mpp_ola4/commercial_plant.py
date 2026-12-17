"""HU TO_116 Planta comercial: validacion de Codigo duplicado dentro del archivo y caso de uso (patron: cambia
load_commercial_plant_use_case real; aqui codigo propio del sandbox). S116-1: el duplicado no distingue mayusculas ni
espacios; si hay alguno se RECHAZA EL CARGUE COMPLETO (no se carga ninguna fila) indicando las filas."""
import logging
import re

from . import config, flags
from .common import LoadResult, cap_errors, err, is_blank, norm, read_table
from .ports import RepositoryError

log = logging.getLogger(__name__)
PARAM_TYPE = "commercial_plant"


def dup_key(codigo):
    """Llave de comparacion del Codigo (S116-1): sin mayusculas ni espacios (bandera OLA4_S116_DUP_IGNORE_CASE_AND_SPACES)."""
    if flags.s116_dup_ignore_case_and_spaces():
        return re.sub(r"\s+", "", codigo).casefold()
    return codigo


def _text(v):
    if isinstance(v, float) and v.is_integer():
        v = int(v)  # codigo numerico de Excel (1001.0) -> "1001"
    return norm(v)


def validate_file(data):
    cfg = config.PARAMS[PARAM_TYPE]
    cols, fields = cfg["valid_columns"], cfg["fields"]
    rows, errors = read_table(data, cols)
    if errors:
        return [], errors
    records, row_errors, groups = [], [], {}
    for n, cells in rows:
        rec = {}
        for col, f in zip(cols, fields):
            v = cells[col]
            if is_blank(v):
                rec[f] = None
                if col == cols[0] or flags.s116_require_all_fields():
                    row_errors.append(dict(err("VALOR_AUSENTE", "El campo '%s' es obligatorio" % col, columna=col), fila=n))
            else:
                rec[f] = _text(v)
        records.append(rec)
        if rec["codigo"] is not None:
            groups.setdefault(dup_key(rec["codigo"]), []).append((n, rec["codigo"]))
    dup_errors = []
    for members in groups.values():
        if len(members) > 1:
            filas = [n for n, _ in members]
            for n, codigo in members[1:]:  # un error por cada fila repetida; la primera aparicion es la original
                e = err("LLAVE_DUPLICADA", config.DUP_MESSAGE.format(key=codigo), fila=n, columna=config.PARAMS[PARAM_TYPE]["valid_columns"][0])
                e["filas"] = filas  # todas las filas con ese Codigo (incluida la original)
                dup_errors.append(e)
    errors = cap_errors(sorted(row_errors + dup_errors, key=lambda e: e["fila"]))
    return ([] if errors else records), errors


class LoadCommercialPlantUseCase:
    def __init__(self, repository):
        self.repo = repository

    def execute(self, file_bytes, file_name, user):
        records, errors = validate_file(file_bytes)
        if errors:
            return self._reject(user, file_name, errors)
        try:
            out = self.repo.replace_all(PARAM_TYPE, records, user, file_name)
        except RepositoryError as exc:
            log.error("Fallo de repositorio en cargue: %s", exc)
            return self._reject(user, file_name, [err("ERROR_REPOSITORIO", "No se pudo guardar el cargue; no se modifico la informacion")])
        return LoadResult(True, out["loaded"], out["replaced"], [], out["fecha_hora"])

    def _reject(self, user, file_name, errors):
        try:
            self.repo.log_rejection(PARAM_TYPE, user, file_name, "; ".join(e["mensaje"] for e in errors[:5]))
        except Exception:
            log.exception("No se pudo auditar el cargue rechazado")
        return LoadResult(False, errors=errors)
