"""SUSTITUTO DE SANDBOX de utils.errors.AppError del backend real (su codigo no esta disponible aqui). Misma firma que usa la plantilla:
AppError(message, code, details). En el real se reutiliza el existente y se borra este archivo."""


class AppError(Exception):
    def __init__(self, message: str, code: str = "UNEXPECTED_ERROR", details: dict = None):
        super().__init__(message)
        self.message = message
        self.code = code
        self.details = details or {}
