"""SUSTITUTO DE SANDBOX de utils.convert_data.parse_percent del codigo del equipo (no disponible aqui).
Contrato de las HU de Vivienda: la celda de Excel trae el porcentaje como fraccion (0.125 = 12,5 %) o con signo % ('12.5%').
Devuelve el valor VISIBLE (12.5) que valida la entidad (0 a 100) y que el SP divide entre 100. Coma decimal aceptada como en el SP."""
from decimal import Decimal, InvalidOperation
from typing import Optional

from utils.errors import AppError


def parse_percent(value, column: str, case_name: str) -> Optional[float]:
    if value is None or (isinstance(value, str) and not value.strip()):
        return None
    try:
        if isinstance(value, bool):
            raise InvalidOperation()
        if isinstance(value, (int, float)):
            visible = Decimal(repr(value)) * 100
        else:
            text = str(value).strip().replace(",", ".")
            visible = Decimal(text[:-1].strip()) if text.endswith("%") else Decimal(text) * 100
        if not visible.is_finite():
            raise InvalidOperation()
    except InvalidOperation:
        raise AppError(message=f"El campo '{column}' debe ser un número decimal o un porcentaje.", code="VALIDATION_ERROR", details={"column": column, "case_name": case_name, "received": str(value)})
    return float(visible)
