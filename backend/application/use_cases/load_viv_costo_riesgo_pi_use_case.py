from typing import Any

from domain.entities.parameters_home_loan.viv_costo_riesgo_pi import VivCostoRiesgoPi
from utils.convert_data import parse_percent
from utils.errors import AppError
from utils.excel_table import read_excel
from utils.excel_validator import ExcelValidator
from utils.text_normalizer import fix_excel_columns

GRID_ID = "viv_costo_riesgo_pi"  # STR_ID en ADMMPP.TBL_CONF_GRID


class LoadVivCostoRiesgoPiUseCase:
    """Cargue masivo de CoR por PI para Vivienda (HU VIV_016), con la plantilla plantilla_backend_cargue v1. No tiene SQL: el SP valida catálogos,
    duplicados y rangos de negocio y responde ok/message."""

    def __init__(self, repository):
        self.repository = repository

    def execute(self, file_bytes: bytes, user: str, case_name: str) -> Any:
        # 1. Entrada requerida
        if not file_bytes or not user or not case_name:
            raise AppError(message="File, user y case_name son requeridos.", code="BAD_REQUEST", details={"has_file_bytes": bool(file_bytes), "user": user, "case_name": case_name})
        if not hasattr(self.repository, "bulk_upsert"):
            raise AppError(message="El repositorio configurado no permite cargar la información.", code="CONFIG_ERROR", details={"case_name": case_name})
        # 2. Columnas esperadas (TBL_CONF_GRID)
        try:
            valid_columns = self.repository.get_columns_excel(GRID_ID)
        except AppError:
            raise
        except Exception as e:
            raise AppError(message="Error al cargar/validar la configuración del caso.", code="CONFIG_ERROR", details={"case_name": case_name, "reason": str(e)})
        # 3. Leer Excel
        try:
            df = read_excel(file_bytes)
        except Exception as e:
            raise AppError(message="No fue posible leer el archivo Excel.", code="PARSE_ERROR", details={"case_name": case_name, "reason": str(e)})
        # 4. Filas y columnas esperadas
        try:
            df = ExcelValidator.normalize_rows(df, valid_columns)
            ExcelValidator.validate_columns(df, valid_columns)
        except AppError:
            raise
        except Exception as e:
            raise AppError(message="Error en las validaciones de negocio.", code="VALIDATION_ERROR", details={"case_name": case_name, "valid_columns": valid_columns, "reason": str(e)})
        # 5. Normalizar estructura
        try:
            df = fix_excel_columns(df=df, expected_columns=valid_columns)
            ExcelValidator.validate_no_duplicate_columns(df)
            df = ExcelValidator.normalize_columns(df)
        except AppError:
            raise
        except Exception as e:
            raise AppError(message="Error al normalizar/validar columnas del Excel.", code="VALIDATION_ERROR", details={"case_name": case_name, "reason": str(e)})
        # 6. Entidades por fila
        entities = []
        try:
            for index, row in df.iterrows():
                try:
                    entities.append(VivCostoRiesgoPi(
                        segmento=row["SEGMENTO"],
                        linea=row["LÍNEA"],
                        rango_monto_inferior=row["RANGO_MONTO_INFERIOR"],
                        rango_pi_inferior=parse_percent(row["RANGO_PI_INFERIOR"], "Rango_PI_inferior", case_name),
                        subrogacion=row["SUBROGACIÓN"],
                        estado_garantia=row["ESTADO_GARANTÍA"],
                        cor_pi_ea=parse_percent(row["COR_PI_EA"], "COR_PI_EA", case_name),
                        user=user,
                    ))
                except AppError as e:
                    raise AppError(message=f"Error en la fila {index + 2}: {e.message}", code=e.code, details={**(e.details or {}), "case_name": case_name, "fila_excel": index + 2})
        except AppError:
            raise
        except Exception as e:
            raise AppError(message="Error al construir las entidades de CoR por PI Vivienda.", code="UNEXPECTED_ERROR", details={"case_name": case_name, "reason": str(e)})
        # 7. Escritura (el SP valida catálogos, duplicados y responde ok/message)
        try:
            return self.repository.bulk_upsert([item.to_dict() for item in entities])
        except AppError:
            raise
        except Exception as e:
            raise AppError(message="Error durante la escritura en base de datos.", code="DB_WRITE_ERROR", details={"reason": str(e)})
