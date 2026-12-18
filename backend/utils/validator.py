"""SUSTITUTO DE SANDBOX de utils.validator.Validator del codigo del equipo (no disponible aqui). Solo lo que usan las entidades Viv*."""


class Validator:
    @staticmethod
    def validate_non_empty(value):
        if value is None or (isinstance(value, float) and value != value) or str(value).strip() == "":
            raise ValueError("El valor no puede estar vacio.")
        return value
