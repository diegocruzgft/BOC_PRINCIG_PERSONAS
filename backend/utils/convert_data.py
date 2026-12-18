"""Sustituto de sandbox de utils.convert_data.parse_percent del equipo (el codigo real no esta en este repositorio)."""
import math

from utils.errors import AppError


def parse_percent(value, column: str, case_name: str):
    """Deja el valor visible del porcentaje (2.35 = 2,35 %); el SP divide entre 100. Acepta numeros y texto como
    '2,35%'. Vacio -> None (la entidad rechaza el campo con su propio mensaje). Texto no numerico -> AppError."""
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return None
    if isinstance(value, bool):
        raise AppError(message=f"La columna '{column}' contiene un valor no numérico.", code="VALIDATION_ERROR", details={"field": column, "received": value, "case_name": case_name})
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).replace("%", "").replace(",", ".").strip()
    if text == "":
        return None
    try:
        return float(text)
    except ValueError:
        raise AppError(message=f"La columna '{column}' contiene un valor no numérico.", code="VALIDATION_ERROR", details={"field": column, "received": value, "case_name": case_name})
