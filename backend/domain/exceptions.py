"""Excepciones compartidas por las capas (sin dependencias)."""


class RepositoryError(Exception):
    """Fallo de acceso a datos al escribir (la base debe haber quedado sin cambios)."""


class InvalidRequest(Exception):
    """Solicitud mal formada (parametros, archivo); la API la traduce a HTTP 400."""


class BusinessRuleError(Exception):
    """Regla de negocio incumplida en un parametro administrable (validacion, duplicado, en uso, sin borrado, no existe).
    Lleva un codigo estable; la capa API lo traduce a HTTP (ver api/admin_params_controller.py)."""

    def __init__(self, code, message, field=None):
        super().__init__(message)
        self.code, self.message, self.field = code, message, field

    def to_dict(self):
        return {"error": self.message, "codigo": self.code, "campo": self.field}


class DuplicateKeyError(RepositoryError):
    """El repositorio detecto la llave de unicidad repetida al escribir (carrera entre dos altas). El caso de uso la traduce."""


class RecordNotFoundError(RepositoryError):
    """El repositorio no encontro el registro al escribir (borrado concurrente)."""
