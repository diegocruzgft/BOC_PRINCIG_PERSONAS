"""Caso de uso de cargue masivo de Planta comercial (HU TO_116). Patron de load_commercial_plant_use_case.py del real (codigo no
disponible: este es codigo propio del sandbox). Aqui vive la validacion de Codigo duplicado dentro del archivo (S116-1): el duplicado no
distingue mayusculas ni espacios; si hay alguno se RECHAZA EL CARGUE COMPLETO (no se carga ninguna fila) indicando las filas. Esta
regla NO esta en el repositorio ni en el SP. Sin SQL, sin Azure Functions."""
import logging
import re

import config
from domain.entities.parameters_administration.commercial_plant import CommercialPlant
from domain.entities.parameters_administration.file_load_control import FileLoadControl
from domain.exceptions import RepositoryError
from infrastructure.repositories.commercial_plant_repository import CommercialPlantRepository
from infrastructure.repositories.file_load_control_repository import FileLoadControlRepository
from utils.parameters_helpers import LoadResult, cap_errors, err, iso, is_blank, norm, read_table

log = logging.getLogger(__name__)
DUP_MESSAGE = "El registro que intenta cargar ya existe para la llave {key}"  # S0: pendiente de validacion del negocio


def dup_key(codigo):
    """Llave de comparacion del Codigo (S116-1): sin mayusculas ni espacios (bandera OLA4_S116_DUP_IGNORE_CASE_AND_SPACES)."""
    if config.s116_dup_ignore_case_and_spaces():
        return re.sub(r"\s+", "", codigo).casefold()
    return codigo


def _text(v):
    if isinstance(v, float) and v.is_integer():
        v = int(v)  # codigo numerico de Excel (1001.0) -> "1001"
    return norm(v)


def validate_file(data):
    """bytes xlsx -> (registros CommercialPlant, errores)."""
    cols, fields = config.CONFIG_JSON_COMMERCIAL_PLANT["VALID_COLUMNS"], config.COMMERCIAL_PLANT_FIELDS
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
                if col == cols[0] or config.s116_require_all_fields():
                    row_errors.append(dict(err("VALOR_AUSENTE", "El campo '%s' es obligatorio" % col, columna=col), fila=n))
            else:
                rec[f] = _text(v)
        records.append(CommercialPlant(**rec))
        if rec["codigo"] is not None:
            groups.setdefault(dup_key(rec["codigo"]), []).append((n, rec["codigo"]))
    dup_errors = []
    for members in groups.values():
        if len(members) > 1:
            filas = [n for n, _ in members]
            for n, codigo in members[1:]:  # un error por cada fila repetida; la primera aparicion es la original
                e = err("LLAVE_DUPLICADA", DUP_MESSAGE.format(key=codigo), fila=n, columna=cols[0])
                e["filas"] = filas  # todas las filas con ese Codigo (incluida la original)
                dup_errors.append(e)
    errors = cap_errors(sorted(row_errors + dup_errors, key=lambda e: e["fila"]))
    return ([] if errors else records), errors


class LoadCommercialPlantUseCase:
    def __init__(self, repository: CommercialPlantRepository, file_load_control: FileLoadControlRepository):
        self.repo = repository
        self.control = file_load_control

    def execute(self, file_bytes, file_name, user):
        records, errors = validate_file(file_bytes)
        if errors:
            return self._reject(user, file_name, errors)
        try:
            replaced, fecha = self.repo.replace_all(records, user)
        except RepositoryError as exc:
            log.error("Fallo de repositorio en cargue: %s", exc)
            return self._reject(user, file_name, [err("ERROR_REPOSITORIO", "No se pudo guardar el cargue; no se modifico la informacion")])
        self.control.log_load(FileLoadControl(config.COMMERCIAL_PLANT, user, "EXITOSO", file_name, len(records), replaced, None, fecha))
        return LoadResult(True, len(records), replaced, [], iso(fecha))

    def _reject(self, user, file_name, errors):
        try:
            self.control.log_load(FileLoadControl(config.COMMERCIAL_PLANT, user, "RECHAZADO", file_name,
                                                  detalle="; ".join(e["mensaje"] for e in errors[:5])))
        except Exception:
            log.exception("No se pudo auditar el cargue rechazado")
        return LoadResult(False, errors=errors)
