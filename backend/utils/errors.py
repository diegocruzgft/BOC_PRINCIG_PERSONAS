"""Error de aplicacion con codigo y detalle (nombre y forma tomados de la plantilla backend_cargue v1).
SUSTITUTO DE SANDBOX: en el codigo real del banco existe utils.errors.AppError; aqui se crea una version minima."""


class AppError(Exception):
    def __init__(self, message: str, code: str = "UNEXPECTED_ERROR", details=None):
        super().__init__(message)
        self.message = message
        self.code = code
        self.details = details
