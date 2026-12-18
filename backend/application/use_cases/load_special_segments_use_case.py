"""Caso de uso de cargue masivo de Tasas segmentos especiales (HU TO_114), con el orden de la plantilla de cargue: entrada requerida ->
columnas de ADMMPP.TBL_CONF_GRID (GRID_ID) -> pd.read_excel -> ExcelValidator (estructura) -> normalizar columnas -> una entidad
TasasSegEspeciales por fila (el primer error corta: "Error en la fila N: ...") -> repository.bulk_upsert. Todo error es un AppError.
Los catalogos (S114-3) y el reemplazo total (@truncate = 1, criterio 2) los hace el SP; si responde ok = 0 se lanza AppError con su mensaje.
Auditoria (file_load_control, que lee TO_117): EXITOSO al terminar y RECHAZADO en el except, que vuelve a lanzar el mismo AppError.
Sin SQL, sin Azure Functions. Sin columnas de porcentaje: la tasa especial MV se envia sin dividir (Q-114-2)."""
import logging
from datetime import datetime, timezone
from io import BytesIO
from typing import Optional

import pandas as pd

import config
from domain.entities.parameters_administration.file_load_control import FileLoadControl
from domain.entities.parameters_administration.tasas_seg_especiales import TasasSegEspeciales
from infrastructure.repositories.specialSegments_repository import SpecialSegmentsRepository
from infrastructure.repositories.file_load_control_repository import FileLoadControlRepository
from utils.errors import AppError
from utils.excel_validator import ExcelValidator, fix_excel_columns
from utils.parameters_helpers import LoadResult, cell_text, iso

log = logging.getLogger(__name__)
GRID_ID = config.GRID_ID_SPECIAL_SEGMENTS  # STR_ID en ADMMPP.TBL_CONF_GRID
PARAM_TYPE = config.SPECIAL_SEGMENTS  # tipo de parametro en file_load_control
# argumento de la entidad, en el orden de las columnas del Excel (mismo orden que COLUMNS_EXCEL)
_ENTITY_ARGS = ("segmento_especial", "segmento", "destino", "seguro_cuota_protegida", "seguro_vive_la_vida", "tasa_especial_mv",
                "fecha_vigencia", "estado")


def _utcnow():
    return datetime.now(timezone.utc).replace(microsecond=0, tzinfo=None)


def _cell(value):
    """Celda de pandas -> texto para la entidad (None si esta vacia o es NaN; fechas como AAAA-MM-DD)."""
    if pd.isna(value):
        return None
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d") if value.time() == datetime.min.time() else value.isoformat(sep=" ")
    return cell_text(value)


class LoadSpecialSegmentsUseCase:
    def __init__(self, repository: SpecialSegmentsRepository, file_load_control: FileLoadControlRepository, clock=_utcnow):
        self.repository = repository
        self.control = file_load_control
        self.clock = clock

    def execute(self, file_bytes: bytes, user: str, case_name: str, file_name: Optional[str] = None):
        # 1. Entrada requerida
        if not file_bytes or not user or not case_name:
            raise AppError(message="File, user y case_name son requeridos.", code="BAD_REQUEST",
                           details={"has_file_bytes": bool(file_bytes), "user": user, "case_name": case_name})
        if not hasattr(self.repository, "bulk_upsert"):
            raise AppError(message="El repositorio configurado no permite cargar la información.", code="CONFIG_ERROR",
                           details={"case_name": case_name})
        processed_at = self.clock()
        # 2. Columnas esperadas (TBL_CONF_GRID)
        try:
            valid_columns = self.repository.get_columns_excel(GRID_ID)
        except AppError:
            raise
        except Exception as exc:
            raise AppError(message="Error al cargar/validar la configuración del caso.", code="CONFIG_ERROR",
                           details={"case_name": case_name, "reason": str(exc)})
        if len(valid_columns) != len(_ENTITY_ARGS):
            raise AppError(message="Error al cargar/validar la configuración del caso.", code="CONFIG_ERROR",
                           details={"case_name": case_name, "reason": f"COLUMNS_EXCEL debe tener {len(_ENTITY_ARGS)} columnas"})
        audit_name = file_name or case_name
        try:
            res = self._load(file_bytes, user, case_name, valid_columns)
        except AppError as exc:
            self._audit(FileLoadControl(PARAM_TYPE, user, "RECHAZADO", audit_name, detalle=exc.message))
            raise
        self._audit(FileLoadControl(PARAM_TYPE, user, "EXITOSO", audit_name, res.insertados, res.registros_anteriores, None, processed_at),
                    strict=True)
        return LoadResult(True, res.insertados, res.registros_anteriores, [], iso(processed_at))

    def _load(self, file_bytes, user, case_name, valid_columns):
        # 3. Leer el Excel
        try:
            df = pd.read_excel(BytesIO(file_bytes), engine="openpyxl")
        except AppError:
            raise
        except Exception as exc:
            raise AppError(message="No fue posible leer el archivo Excel.", code="PARSE_ERROR",
                           details={"case_name": case_name, "reason": str(exc)})
        # 4. Validaciones de negocio de la estructura del archivo
        try:
            df = ExcelValidator.normalize_rows(df, valid_columns)
            ExcelValidator.validate_columns(df, valid_columns)
        except AppError:
            raise
        except Exception as exc:
            raise AppError(message="Error en las validaciones de negocio.", code="VALIDATION_ERROR",
                           details={"case_name": case_name, "valid_columns": valid_columns, "reason": str(exc)})
        # 5. Normalizar y validar las columnas
        try:
            df = fix_excel_columns(df=df, expected_columns=valid_columns)
            ExcelValidator.validate_no_duplicate_columns(df)
            df = ExcelValidator.normalize_columns(df)
        except AppError:
            raise
        except Exception as exc:
            raise AppError(message="Error al normalizar/validar columnas del Excel.", code="VALIDATION_ERROR",
                           details={"case_name": case_name, "reason": str(exc)})
        # 6. Una entidad por fila: el primer error corta el cargue (fila Excel = indice + 2)
        entities = []
        try:
            for index, row in df.iterrows():
                try:
                    entities.append(TasasSegEspeciales(**dict(zip(_ENTITY_ARGS, (_cell(row[c]) for c in valid_columns))), user=user))
                except AppError as exc:
                    field = (exc.details or {}).get("field")
                    column = valid_columns[_ENTITY_ARGS.index(field)] if field in _ENTITY_ARGS else None
                    raise AppError(message=f"Error en la fila {index + 2}: {exc.message}", code=exc.code,
                                   details={**(exc.details or {}), "case_name": case_name, "fila_excel": index + 2, "columna": column})
        except AppError:
            raise
        except Exception as exc:
            raise AppError(message="Error al construir las entidades de Tasas segmentos especiales.", code="UNEXPECTED_ERROR",
                           details={"case_name": case_name, "reason": str(exc)})
        # 7. Escritura (el SP valida catalogos y reemplaza todo)
        try:
            res = self.repository.bulk_upsert([item.to_dict() for item in entities])
        except AppError:
            raise
        except Exception as exc:
            log.error("Fallo de repositorio en cargue: %s", type(exc).__name__)
            raise AppError(message="Error durante la escritura en base de datos.", code="DB_WRITE_ERROR", details={"reason": str(exc)})
        if not res.ok:
            raise AppError(message=res.message, code="VALIDATION_ERROR", details={"case_name": case_name})  # mensaje del SP, tal cual
        return res

    def _audit(self, record, strict=False):
        """Auditoria del cargue (file_load_control, que lee TO_117). Un rechazo se audita sin tapar el error original."""
        try:
            self.control.log_load(record)
        except Exception:
            if strict:
                raise
            log.error("No se pudo auditar el cargue rechazado")
