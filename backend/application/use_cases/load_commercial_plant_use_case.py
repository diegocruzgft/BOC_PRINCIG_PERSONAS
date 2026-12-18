"""Caso de uso de cargue masivo de Planta comercial (HU TO_116). Patron de load_commercial_plant_use_case.py del real (codigo no
disponible: este es codigo propio del sandbox) con el orden de la plantilla de cargue: entrada requerida -> columnas de
ADMMPP.TBL_CONF_GRID (GRID_ID) -> leer el Excel y validar su estructura (utils.parameters_helpers.read_table: ilegible, vacio, columnas
faltantes o duplicadas, sin registros) -> una entidad PlantaComercial por fila (error "Error en la fila N: ...") -> repositorio.bulk_upsert.
El rechazo de Codigo duplicado (criterio 1, S116-1: sin mayusculas ni espacios, cargue completo) lo hace el SP existente
SP_INSERT_PLANTA_COMERCIAL con su mensaje real, que se devuelve tal cual: no se valida aqui (sin duplicar la regla).
Sin SQL, sin Azure Functions. Sin columnas de porcentaje: no se usa parse_percent."""
import logging
from datetime import datetime, timezone

import config
from domain.entities.parameters_administration.file_load_control import FileLoadControl
from domain.entities.parameters_administration.planta_comercial import PlantaComercial
from domain.exceptions import RepositoryError
from infrastructure.repositories.commercial_plant_repository import CommercialPlantRepository
from infrastructure.repositories.file_load_control_repository import FileLoadControlRepository
from utils.errors import AppError
from utils.parameters_helpers import LoadResult, cap_errors, cell_text, err, iso, read_table

log = logging.getLogger(__name__)
GRID_ID = config.GRID_ID_COMMERCIAL_PLANT  # STR_ID en ADMMPP.TBL_CONF_GRID
# Mensaje REAL del SP existente SP_INSERT_PLANTA_COMERCIAL (Kora). Solo sirve para clasificar el codigo de error; el texto que ve el
# usuario es el que devuelve el SP. tests/test_sp_contract.py comprueba que coincide con el SQL del sandbox.
SP_DUPLICATE_MESSAGE = "El archivo contiene códigos comerciales duplicados."
# argumento de la entidad, en el orden de las columnas del Excel (S116-2)
_ENTITY_ARGS = ("codigo", "usuario_comercial_originador", "zona_comercial")


def _utcnow():
    return datetime.now(timezone.utc).replace(microsecond=0, tzinfo=None)


class LoadCommercialPlantUseCase:
    def __init__(self, repository: CommercialPlantRepository, file_load_control: FileLoadControlRepository, clock=_utcnow):
        self.repo = repository
        self.control = file_load_control
        self.clock = clock

    def execute(self, file_bytes, file_name, user):
        case_name = config.COMMERCIAL_PLANT_NAME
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
        # 6. Entidades por fila (codigo numerico de Excel 1001.0 -> "1001" por cell_text)
        entities = []
        for number, cells in rows:
            try:
                entities.append(PlantaComercial(**dict(zip(_ENTITY_ARGS, (cell_text(cells[c]) for c in valid_columns))), user=user))
            except AppError as exc:
                field = (exc.details or {}).get("field")
                column = valid_columns[_ENTITY_ARGS.index(field)] if field in _ENTITY_ARGS else None
                errors.append(err(exc.code, f"Error en la fila {number}: {exc.message}", fila=number, columna=column))
        if errors:
            return self._reject(user, file_name, cap_errors(errors))
        # 7. Escritura (el SP rechaza codigos duplicados y responde ok/message)
        try:
            res = self.repo.bulk_upsert([e.to_dict() for e in entities])  # reemplazo total
        except RepositoryError as exc:
            log.error("Fallo de repositorio en cargue: %s", exc)
            return self._reject(user, file_name, [err("ERROR_REPOSITORIO", "No se pudo guardar el cargue; no se modifico la informacion")])
        if not res.ok:
            code = "LLAVE_DUPLICADA" if res.message == SP_DUPLICATE_MESSAGE else "VALIDACION_SP"
            return self._reject(user, file_name, [err(code, res.message)])  # mensaje del SP, tal cual
        self.control.log_load(FileLoadControl(config.COMMERCIAL_PLANT, user, "EXITOSO", file_name, res.insertados,
                                              res.registros_anteriores, None, processed_at))
        return LoadResult(True, res.insertados, res.registros_anteriores, [], iso(processed_at))

    def _reject(self, user, file_name, errors):
        try:
            self.control.log_load(FileLoadControl(config.COMMERCIAL_PLANT, user, "RECHAZADO", file_name,
                                                  detalle="; ".join(e["mensaje"] for e in errors[:5])))
        except Exception:
            log.exception("No se pudo auditar el cargue rechazado")
        return LoadResult(False, errors=errors)
