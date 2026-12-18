"""Sustituto de sandbox de utils.errors del equipo (el codigo real no esta en este repositorio). Mismo contrato de uso:
AppError(message, code, details)."""


class AppError(Exception):
    def __init__(self, message: str, code: str = "UNEXPECTED_ERROR", details: dict = None):
        super().__init__(message)
        self.message = message
        self.code = code
        self.details = details
