"""SUSTITUTO DE SANDBOX de utils.errors.AppError del codigo del equipo (no disponible aqui): mismo uso (message, code, details)."""


class AppError(Exception):
    def __init__(self, message: str, code: str = "UNEXPECTED_ERROR", details=None):
        super().__init__(message)
        self.message = message
        self.code = code
        self.details = details or {}
