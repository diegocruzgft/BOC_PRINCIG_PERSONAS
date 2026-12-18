"""Caso de uso de cargue masivo de Tasas segmentos especiales (HU TO_114). Patron de load_special_segments_use_case.py del real (codigo
no disponible: este es codigo propio del sandbox) con el orden de la plantilla de cargue: entrada requerida -> columnas de
ADMMPP.TBL_CONF_GRID (GRID_ID) -> leer el Excel y validar su estructura (utils.parameters_helpers.read_table: ilegible, vacio, columnas
faltantes o duplicadas, sin registros) -> una entidad TasasSegEspeciales por fila (error "Error en la fila N: ...") -> repositorio.bulk_upsert.
Las validaciones de negocio que dependen de la base (catalogos S114-3) las hace el SP (pasos 6 a 8) y su mensaje se devuelve tal cual.
Cada cargue exitoso BORRA TODO lo anterior (criterio 2, @truncate = 1); uno fallido no cambia nada. Sin SQL, sin Azure Functions.
Sin columnas de porcentaje: no se usa parse_percent (la tasa especial MV se envia sin dividir, Q-114-2)."""
import logging
from datetime import datetime, timezone

import config
from domain.entities.parameters_administration.file_load_control import FileLoadControl
from domain.entities.parameters_administration.tasas_seg_especiales import TasasSegEspeciales
from domain.exceptions import RepositoryError
from infrastructure.repositories.file_load_control_repository import FileLoadControlRepository
from infrastructure.repositories.specialSegments_repository import SpecialSegmentsRepository
from utils.errors import AppError
from utils.parameters_helpers import LoadResult, cap_errors, cell_text, err, iso, read_table

log = logging.getLogger(__name__)
GRID_ID = config.GRID_ID_SPECIAL_SEGMENTS  # STR_ID en ADMMPP.TBL_CONF_GRID
# argumento de la entidad (en el orden de las columnas del Excel) -> mismo orden que COLUMNS_EXCEL
_ENTITY_ARGS = ("segmento_especial", "segmento", "destino", "seguro_cuota_protegida", "seguro_vive_la_vida", "tasa_especial_mv",
                "fecha_vigencia", "estado")


def _utcnow():
    return datetime.now(timezone.utc).replace(microsecond=0, tzinfo=None)


class LoadSpecialSegmentsUseCase:
    def __init__(self, repository: SpecialSegmentsRepository, file_load_control: FileLoadControlRepository, clock=_utcnow):
        self.repo = repository
        self.control = file_load_control
        self.clock = clock

    def execute(self, file_bytes, file_name, user):
        case_name = config.SPECIAL_SEGMENTS_NAME
        # 1. Entrada requerida
        if not file_bytes or not user or not file_name:
            raise AppError(message="File, user y case_name son requeridos.", code="BAD_REQUEST",
                           details={"has_file_bytes": bool(file_bytes), "user": user, "case_name": case_name})
        if not hasattr(self.repo, "bulk_upsert"):
            raise AppError(message="El repositorio configurado no permite cargar la información.", code="CONFIG_ERROR",
                           details={"case_name": case_name})
        processed_at = self.clock()
        # 2. Columnas esperadas (TBL_CONF_GRID)
        try:
            valid_columns = self.repo.get_columns_excel(GRID_ID)
        except AppError:
            raise
        except Exception as exc:
            raise AppError(message="Error al cargar/validar la configuración del caso.", code="CONFIG_ERROR",
                           details={"case_name": case_name, "reason": str(exc)})
        if len(valid_columns) != len(_ENTITY_ARGS):
            raise AppError(message="Error al cargar/validar la configuración del caso.", code="CONFIG_ERROR",
                           details={"case_name": case_name, "reason": f"COLUMNS_EXCEL debe tener {len(_ENTITY_ARGS)} columnas"})
        # 3 a 5. Leer el Excel y validar su estructura
        rows, errors = read_table(file_bytes, valid_columns)
        if errors:
            return self._reject(user, file_name, errors)
        # 6. Entidades por fila
        entities = []
        for number, cells in rows:
            try:
                entities.append(TasasSegEspeciales(**dict(zip(_ENTITY_ARGS, (cell_text(cells[c]) for c in valid_columns))), user=user))
            except AppError as exc:
                field = (exc.details or {}).get("field")
                column = valid_columns[_ENTITY_ARGS.index(field)] if field in _ENTITY_ARGS else None
                errors.append(err(exc.code, f"Error en la fila {number}: {exc.message}", fila=number, columna=column))
        if errors:
            return self._reject(user, file_name, cap_errors(errors))
        # 7. Escritura (el SP valida catalogos y responde ok/message)
        try:
            res = self.repo.bulk_upsert([e.to_dict() for e in entities])  # criterio 2: @truncate = 1 borra todo
        except RepositoryError as exc:
            log.error("Fallo de repositorio en cargue: %s", exc)
            return self._reject(user, file_name, [err("ERROR_REPOSITORIO", "No se pudo guardar el cargue; no se modifico la informacion")])
        if not res.ok:
            return self._reject(user, file_name, [err("VALIDACION_SP", res.message)])  # mensaje del SP, tal cual
        self.control.log_load(FileLoadControl(config.SPECIAL_SEGMENTS, user, "EXITOSO", file_name, res.insertados,
                                              res.registros_anteriores, None, processed_at))
        return LoadResult(True, res.insertados, res.registros_anteriores, [], iso(processed_at))

    def _reject(self, user, file_name, errors):
        try:
            self.control.log_load(FileLoadControl(config.SPECIAL_SEGMENTS, user, "RECHAZADO", file_name,
                                                  detalle="; ".join(e["mensaje"] for e in errors[:5])))
        except Exception:
            log.exception("No se pudo auditar el cargue rechazado")
        return LoadResult(False, errors=errors)
