"""HU TO_114 Tasas segmentos especiales: validacion del cargue y caso de uso (patron: cambia load_special_segments_use_case
real; aqui codigo propio del sandbox). Cada cargue exitoso BORRA TODO lo anterior (criterio 2); uno fallido no cambia nada."""
import logging
import re
from decimal import Decimal, InvalidOperation

from . import config, flags
from .common import LoadResult, cap_errors, err, is_blank, norm, read_table
from .ports import RepositoryError

log = logging.getLogger(__name__)
PARAM_TYPE = "special_segments"


def parse_tasa(v):
    """TASA ESPECIAL MV: SOLO se exige que sea numerica y >= 0 (formato, escala y rango NO definidos: pregunta abierta Q-114-2).
    Acepta 1.5, '1.5', '1.5%' (punto decimal)."""
    if isinstance(v, bool):
        return None, "debe ser numerica"
    try:
        if isinstance(v, str):
            s = v.strip().rstrip("%").strip()
            if not re.fullmatch(r"[+-]?(\d+(\.\d*)?|\.\d+)", s):
                return None, "debe ser numerica (punto decimal)"
            d = Decimal(s)
        elif isinstance(v, (int, float)):
            d = Decimal(repr(v))
        else:
            return None, "debe ser numerica"
    except InvalidOperation:
        return None, "debe ser numerica"
    if d < 0:
        return None, "debe ser mayor o igual a 0"
    return d, None


def validate_file(data, catalogs):
    """bytes xlsx + catalogos {nombre: [valores]} -> (registros, errores)."""
    cfg = config.PARAMS[PARAM_TYPE]
    cols, fields = cfg["valid_columns"], cfg["fields"]
    rows, errors = read_table(data, cols)
    if errors:
        return [], errors
    lookup = {f: {norm(v).casefold(): v for v in catalogs.get(cat, [])} for f, cat in cfg["catalogs"].items()}
    records = []
    for n, cells in rows:
        rec, row_errors = {}, []
        for col, f in zip(cols, fields):
            v = cells[col]
            if is_blank(v):
                if flags.s114_require_all_fields():
                    row_errors.append(err("VALOR_AUSENTE", "El campo '%s' es obligatorio" % col, columna=col))
                rec[f] = None
            elif f == "tasa_especial_mv":
                rec[f], e = parse_tasa(v)
                if e:
                    row_errors.append(err("VALOR_INVALIDO", "'%s' %s" % (col, e), columna=col))
            else:
                rec[f] = norm(v) if isinstance(v, str) else v  # seguros, fecha y estado: tal cual (Q-114-3)
                if isinstance(rec[f], float) and rec[f].is_integer():
                    rec[f] = int(rec[f])
        if flags.s114_validate_catalogs():  # S114-3 (por confirmar)
            for col, f in zip(cols, fields):
                if f in lookup and rec.get(f) is not None:
                    hit = lookup[f].get(norm(rec[f]).casefold())
                    if hit is None:
                        row_errors.append(err("FUERA_DE_CATALOGO", "El valor '%s' de '%s' no existe en %s"
                                              % (rec[f], col, cfg["catalogs"][f]), columna=col))
                    else:
                        rec[f] = hit  # se guarda la escritura del catalogo
        for e in row_errors:
            e["fila"] = n
        errors += row_errors
        records.append(rec)
        if len(errors) >= config.max_errors():
            break
    errors = cap_errors(errors)
    return ([] if errors else records), errors


class LoadSpecialSegmentsUseCase:
    def __init__(self, repository):
        self.repo = repository

    def execute(self, file_bytes, file_name, user):
        cfg = config.PARAMS[PARAM_TYPE]
        catalogs = {cat: self.repo.get_catalog(cat) for cat in cfg["catalogs"].values()}
        records, errors = validate_file(file_bytes, catalogs)
        if errors:
            return self._reject(user, file_name, errors)
        try:
            out = self.repo.replace_all(PARAM_TYPE, records, user, file_name)  # criterio 2: borra todo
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
