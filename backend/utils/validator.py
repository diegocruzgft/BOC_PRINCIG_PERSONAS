"""SUSTITUTO DE SANDBOX de utils.validator.Validator del backend real (su codigo no esta disponible aqui). Solo trae lo que usan las
entidades de cargue: validate_non_empty. En el real se reutiliza el existente y se borra este archivo."""


class Validator:
    @staticmethod
    def validate_non_empty(value) -> None:
        """Lanza ValueError si el valor es None, un texto vacio (solo espacios) o NaN de pandas (celda vacia de Excel)."""
        if value is None or str(value).strip() == "" or str(value).strip().lower() == "nan":
            raise ValueError("El valor es obligatorio.")
