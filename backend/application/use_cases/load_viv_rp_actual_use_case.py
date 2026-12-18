from decimal import Decimal
from typing import Any

import config
from application.use_cases.load_current_weighted_profitability_home_loan_params_use_case import check_escala, fmt
from domain.entities.parameters_home_loan.viv_rp_actual import VivRpActual
from utils.convert_data import parse_percent
from utils.errors import AppError
from utils.excel_validator import ExcelValidator, read_excel_frame
from utils.text_normalizer import fix_excel_columns
from utils.xlsx_reader import XlsxError

GRID_ID = "viv_rp_actual"  # STR_ID en ADMMPP.TBL_CONF_GRID


def _check_review_rules(entities, filas, case_name: str) -> None:
    """Reglas por confirmar que el SP NO cubre, conmutables en config.cwp_flags(): escala S020-2, ponderación S020-3 y
    Piso <= Techo S020-6. Se evalúan sobre las entidades ya validadas; la primera fila con error se informa con su número."""
    flags = config.cwp_flags()
    errors = []
    keys, scale_entries = set(), []
    for entity, fila in zip(entities, filas):
        if flags["validar_ponderacion"]:
            total = Decimal(repr(entity.pond_portafolio_actual)) + Decimal(repr(entity.pond_portafolio_nuevo))
            if abs(total - 100) > flags["ponderacion_tolerancia"]:
                errors.append((fila, "PONDERACION_NO_SUMA_100", f"La suma de 'pond_portafolio_actual' y 'pond_portafolio_nuevo' es {fmt(total)} y debe ser 100 (tolerancia {fmt(flags['ponderacion_tolerancia'])})"))
        if flags["validar_piso_le_techo"] and entity.piso_rp_actual > entity.techo_rp_actual:
            errors.append((fila, "PISO_MAYOR_TECHO", f"'piso_rp_actual' ({entity.piso_rp_actual}) no puede ser mayor que 'techo_rp_actual' ({entity.techo_rp_actual})"))
        rec = {"segmento": entity.segmento, "linea": entity.linea, "rango_inferior": Decimal(repr(entity.rango_inferior_rp_actual)), "cluster": entity.cluster, "rango_cluster": entity.rango_cluster}
        key = tuple(rec[k].casefold() if isinstance(rec[k], str) else rec[k] for k in config.CWP_KEY_FIELDS)
        if key not in keys:  # la llave repetida la informa el SP (S0 v2), no la escala
            keys.add(key)
            scale_entries.append((fila, rec))
    for scale_error in check_escala(scale_entries, flags["escala_agrupar_por"], flags["escala_estricta"]):
        errors.append((scale_error["fila"], scale_error["codigo"], scale_error["mensaje"]))
    if errors:
        fila, code, message = min(errors, key=lambda e: e[0])
        raise AppError(message=f"Error en la fila {fila}: {message}", code=code, details={"case_name": case_name, "fila_excel": fila})


class LoadVivRpActualUseCase:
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
            df = read_excel_frame(file_bytes)
        except XlsxError as e:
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
        entities, filas = [], []
        try:
            for index, row in df.iterrows():
                try:
                    entities.append(
                        VivRpActual(
                            segmento=row["SEGMENTO"],
                            linea=row["LÍNEA"],
                            rango_inferior_rp_actual=parse_percent(row["RANGO_INFERIOR_RP_ACTUAL"], "RANGO_INFERIOR_RP_ACTUAL", case_name),
                            cluster=row["CLÚSTER"],
                            rango_cluster=row["RANGO_CLUSTER"],
                            piso_rp_actual=parse_percent(row["PISO_RP_ACTUAL"], "PISO_RP_ACTUAL", case_name),
                            techo_rp_actual=parse_percent(row["TECHO_RP_ACTUAL"], "TECHO_RP_ACTUAL", case_name),
                            pond_portafolio_actual=parse_percent(row["PARAMETRO_PONDERACION_PORTAFOLIO_ACTUAL"], "PARAMETRO_PONDERACION_PORTAFOLIO_ACTUAL", case_name),
                            pond_portafolio_nuevo=parse_percent(row["PARAMETRO_PONDERACION_PORTAFOLIO_NUEVO"], "PARAMETRO_PONDERACION_PORTAFOLIO_NUEVO", case_name),
                            user=user,
                        )
                    )
                    filas.append(index + 2)
                except AppError as e:
                    raise AppError(message=f"Error en la fila {index + 2}: {e.message}", code=e.code, details={**(e.details or {}), "case_name": case_name, "fila_excel": index + 2})
            _check_review_rules(entities, filas, case_name)
        except AppError:
            raise
        except Exception as e:
            raise AppError(message="Error al construir las entidades de RP Actual Vivienda.", code="UNEXPECTED_ERROR", details={"case_name": case_name, "reason": str(e)})
        # 7. Escritura (el SP valida catálogos, duplicados y responde ok/message)
        try:
            return self.repository.bulk_upsert([item.to_dict() for item in entities])
        except AppError:
            raise
        except Exception as e:
            raise AppError(message="Error durante la escritura en base de datos.", code="DB_WRITE_ERROR", details={"reason": str(e)})
