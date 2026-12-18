"""Sustituto de sandbox de utils.validator.Validator del equipo (el codigo real no esta en este repositorio)."""
import math


class Validator:
    @staticmethod
    def validate_non_empty(value) -> None:
        """Lanza ValueError si el valor es None, NaN o texto vacio."""
        if value is None or (isinstance(value, float) and math.isnan(value)) or str(value).strip() == "":
            raise ValueError("El valor es obligatorio.")
