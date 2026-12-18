from io import BytesIO
from typing import Any

import pandas as pd  # ola4: pandas real; en las pruebas sin pandas se registra tests/pandas_double.py

from domain.entities.parameters_home_loan.viv_opex import VivOpex
from utils.convert_data import parse_percent
from utils.errors import AppError
from utils.excel_validator import ExcelValidator, fix_excel_columns  # sustitutos de sandbox de la rama (ola4)

GRID_ID = "viv_opex"  # STR_ID en ADMMPP.TBL_CONF_GRID


class LoadVivOpexUseCase:
    def __init__(self, repository):
        self.repository = repository

    def execute(self, file_bytes: bytes, user: str, case_name: str) -> Any:
        # 1. Entrada requerida
        if not file_bytes or not user or not case_name:
            raise AppError(
                message="File, user y case_name son requeridos.",
                code="BAD_REQUEST",
                details={"has_file_bytes": bool(file_bytes), "user": user, "case_name": case_name},
            )
        if not hasattr(self.repository, "bulk_upsert"):
            raise AppError(
                message="El repositorio configurado no permite cargar la información.",
                code="CONFIG_ERROR",
                details={"case_name": case_name},
            )
        # 2. Columnas esperadas (TBL_CONF_GRID)
        try:
            valid_columns = self.repository.get_columns_excel(GRID_ID)
        except AppError:
            raise
        except Exception as e:
            raise AppError(
                message="Error al cargar/validar la configuración del caso.",
                code="CONFIG_ERROR",
                details={"case_name": case_name, "reason": str(e)},
            )
        # 3. Leer Excel
        try:
            df = pd.read_excel(BytesIO(file_bytes), engine="openpyxl")
        except Exception as e:
            raise AppError(
                message="No fue posible leer el archivo Excel.",
                code="PARSE_ERROR",
                details={"case_name": case_name, "reason": str(e)},
            )
        # 4. Filas y columnas esperadas
        try:
            df = ExcelValidator.normalize_rows(df, valid_columns)
            ExcelValidator.validate_columns(df, valid_columns)
        except AppError:
            raise
        except Exception as e:
            raise AppError(
                message="Error en las validaciones de negocio.",
                code="VALIDATION_ERROR",
                details={"case_name": case_name, "valid_columns": valid_columns, "reason": str(e)},
            )
        # 5. Normalizar estructura
        try:
            df = fix_excel_columns(df=df, expected_columns=valid_columns)
            ExcelValidator.validate_no_duplicate_columns(df)
            df = ExcelValidator.normalize_columns(df)
        except AppError:
            raise
        except Exception as e:
            raise AppError(
                message="Error al normalizar/validar columnas del Excel.",
                code="VALIDATION_ERROR",
                details={"case_name": case_name, "reason": str(e)},
            )
        # 6. Entidades por fila
        entities = []
        try:
            for index, row in df.iterrows():
                row = {str(k).upper(): v for k, v in row.items()}  # ola4: su ExcelValidator.normalize_columns no pasa a mayusculas
                try:
                    entities.append(
                        VivOpex(
                            segmento=row["SEGMENTO"],
                            linea=row["LÍNEA"],
                            rango_plazo_inferior=row["RANGO_PLAZO_INFERIOR"],
                            rango_monto_inferior=row["RANGO_MONTO_INFERIOR"],
                            opex_ea=parse_percent(row["OPEX_EA"], "OPEX_EA", case_name),
                            user=user,
                        )
                    )
                except AppError as e:
                    raise AppError(
                        message=f"Error en la fila {index + 2}: {e.message}",
                        code=e.code,
                        details={**(e.details or {}), "case_name": case_name, "fila_excel": index + 2},
                    )
        except AppError:
            raise
        except Exception as e:
            raise AppError(
                message="Error al construir las entidades de Opex Vivienda.",
                code="UNEXPECTED_ERROR",
                details={"case_name": case_name, "reason": str(e)},
            )
        # 7. Escritura (el SP valida catálogos, duplicados y responde ok/message)
        try:
            return self.repository.bulk_upsert([item.to_dict() for item in entities])
        except AppError:
            raise
        except Exception as e:
            raise AppError(
                message="Error durante la escritura en base de datos.",
                code="DB_WRITE_ERROR",
                details={"reason": str(e)},
            )
