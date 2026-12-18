"""SUSTITUTO DE SANDBOX de utils.convert_data.parse_percent (existe en el codigo real del banco).
parse_percent deja el valor VISIBLE: 2.35, '2,35' o '2.35%' -> 2.35 (no divide entre 100; eso lo hace el SP)."""
import math

from utils.errors import AppError


def parse_percent(value, column_name: str, case_name: str) -> float:
    if isinstance(value, bool):
        raise AppError(message=f"El campo '{column_name}' debe ser un número o un porcentaje.", code="VALIDATION_ERROR", details={"field": column_name, "received": value, "case_name": case_name})
    if isinstance(value, (int, float)):
        number = float(value)
    else:
        text = "" if value is None else str(value).strip().replace("%", "").replace(",", ".").strip()
        try:
            number = float(text)
        except ValueError:
            raise AppError(message=f"El campo '{column_name}' debe ser un número o un porcentaje.", code="VALIDATION_ERROR", details={"field": column_name, "received": value, "case_name": case_name})
    if math.isnan(number):
        raise AppError(message=f"El campo '{column_name}' debe ser un número o un porcentaje.", code="VALIDATION_ERROR", details={"field": column_name, "received": value, "case_name": case_name})
    return number
