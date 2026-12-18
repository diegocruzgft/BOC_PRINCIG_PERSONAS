"""Caso de uso de cargue masivo de Tasas segmentos especiales (HU TO_114). Patron de load_special_segments_use_case.py del real (codigo
no disponible: este es codigo propio del sandbox). Aqui viven TODAS las reglas de negocio del cargue (estructura del archivo, tasa
numerica, catalogos S114-3); el repositorio solo accede a datos. Cada cargue exitoso BORRA TODO lo anterior (criterio 2); uno
fallido no cambia nada. Sin SQL, sin Azure Functions."""
import logging
import re
from decimal import Decimal, InvalidOperation

import config
from domain.entities.parameters_administration.file_load_control import FileLoadControl
from domain.entities.parameters_administration.special_segments import SpecialSegments, SpecialSegmentsCatalogs
from domain.exceptions import RepositoryError
from infrastructure.repositories.file_load_control_repository import FileLoadControlRepository
from infrastructure.repositories.specialSegments_repository import SpecialSegmentsRepository
from utils.parameters_helpers import LoadResult, cap_errors, err, iso, is_blank, norm, read_table

log = logging.getLogger(__name__)
# campo -> catalogo del repositorio (S114-3)
_CATALOG_ATTR = {"segmento_especial": "segmentos_especiales", "segmento": "segmentos", "destino": "destinos"}
_CATALOG_LABEL = {"segmento_especial": "special_segments_admin", "segmento": "segments_catalog", "destino": "destinations_catalog"}


def parse_tasa(v):
    """TASA ESPECIAL MV: SOLO se exige que sea numerica y >= 0 (formato, escala y rango NO definidos: pregunta abierta Q-114-2).
    Acepta 1.5, '1.5', '1.5%' (punto decimal). -> (Decimal, None) o (None, motivo)."""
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


def _text(v):
    if isinstance(v, float) and v.is_integer():
        v = int(v)  # numero de Excel (1.0) -> "1"
    return norm(v)


def validate_file(data, catalogs: SpecialSegmentsCatalogs):
    """bytes xlsx + catalogos -> (registros SpecialSegments, errores)."""
    cols, fields = config.CONFIG_JSON_SPECIAL_SEGMENTS["VALID_COLUMNS"], config.SPECIAL_SEGMENTS_FIELDS
    rows, errors = read_table(data, cols)
    if errors:
        return [], errors
    lookup = {f: {norm(v).casefold(): v for v in getattr(catalogs, attr)} for f, attr in _CATALOG_ATTR.items()}
    records = []
    for n, cells in rows:
        rec, row_errors = {}, []
        for col, f in zip(cols, fields):
            v = cells[col]
            if is_blank(v):
                if config.s114_require_all_fields():
                    row_errors.append(err("VALOR_AUSENTE", "El campo '%s' es obligatorio" % col, columna=col))
                rec[f] = None
            elif f == "tasa_especial_mv":
                rec[f], e = parse_tasa(v)
                if e:
                    row_errors.append(err("VALOR_INVALIDO", "'%s' %s" % (col, e), columna=col))
            else:
                rec[f] = _text(v)  # seguros, fecha y estado: tal cual, como texto (Q-114-3)
        if config.s114_validate_catalogs():  # S114-3 (por confirmar)
            for col, f in zip(cols, fields):
                if f in lookup and rec.get(f) is not None:
                    hit = lookup[f].get(norm(rec[f]).casefold())
                    if hit is None:
                        row_errors.append(err("FUERA_DE_CATALOGO", "El valor '%s' de '%s' no existe en %s"
                                              % (rec[f], col, _CATALOG_LABEL[f]), columna=col))
                    else:
                        rec[f] = hit  # se guarda la escritura del catalogo
        for e in row_errors:
            e["fila"] = n
        errors += row_errors
        records.append(SpecialSegments(**rec))
        if len(errors) >= config.max_errors():
            break
    errors = cap_errors(errors)
    return ([] if errors else records), errors


class LoadSpecialSegmentsUseCase:
    def __init__(self, repository: SpecialSegmentsRepository, file_load_control: FileLoadControlRepository):
        self.repo = repository
        self.control = file_load_control

    def execute(self, file_bytes, file_name, user):
        records, errors = validate_file(file_bytes, self.repo.get_catalogs())
        if errors:
            return self._reject(user, file_name, errors)
        try:
            replaced, fecha = self.repo.replace_all(records, user)  # criterio 2: borra todo
        except RepositoryError as exc:
            log.error("Fallo de repositorio en cargue: %s", exc)
            return self._reject(user, file_name, [err("ERROR_REPOSITORIO", "No se pudo guardar el cargue; no se modifico la informacion")])
        self.control.log_load(FileLoadControl(config.SPECIAL_SEGMENTS, user, "EXITOSO", file_name, len(records), replaced, None, fecha))
        return LoadResult(True, len(records), replaced, [], iso(fecha))

    def _reject(self, user, file_name, errors):
        try:
            self.control.log_load(FileLoadControl(config.SPECIAL_SEGMENTS, user, "RECHAZADO", file_name,
                                                  detalle="; ".join(e["mensaje"] for e in errors[:5])))
        except Exception:
            log.exception("No se pudo auditar el cargue rechazado")
        return LoadResult(False, errors=errors)
