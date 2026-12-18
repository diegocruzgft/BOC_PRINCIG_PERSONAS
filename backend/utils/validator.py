"""SUSTITUTO DE SANDBOX de utils.validator.Validator (existe en el codigo real del banco; aqui solo lo minimo que usan las entidades)."""


class Validator:
    @staticmethod
    def validate_non_empty(value):
        """Lanza ValueError si el valor es None o texto vacio (solo espacios)."""
        if value is None or (isinstance(value, str) and value.strip() == "") or str(value).strip().lower() == "nan":
            raise ValueError("El valor es obligatorio.")
        return value
