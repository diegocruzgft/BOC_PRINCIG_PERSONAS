import math

from utils.validator import Validator
from utils.time import get_current_date
from utils.errors import AppError


class VivFactorAjusteFtp:
    """Entidad de Factor Ajuste FTP para Vivienda (HU VIV_014). Columnas del Excel: Producto, Tipo Tasa, Plazo, Factor Ajuste FTP. Campos adicionales: user, processed_date.
    Los porcentajes se guardan con su valor visible (2.35 = 2.35 %); el SP los divide entre 100."""

    def __init__(self, producto: str, tipo_tasa: str, plazo: int, factor_ajuste_ftp: float, user: str):
        try:
            for field_name, value in [("producto", producto), ("tipo_tasa", tipo_tasa), ("user", user)]:
                try:
                    Validator.validate_non_empty(value)
                except Exception:
                    raise AppError(message=f"El campo '{field_name}' es obligatorio.", code="VALIDATION_ERROR", details={"field": field_name, "received": value})
            try:
                plazo = float(plazo)
                if math.isnan(plazo) or not plazo.is_integer() or plazo < 1 or plazo > 2147483647:
                    raise ValueError()
            except (TypeError, ValueError):
                raise AppError(message="El campo 'plazo' debe ser un número entero mayor a cero.", code="VALIDATION_ERROR", details={"field": "plazo", "received": plazo})
            try:
                factor_ajuste_ftp = float(factor_ajuste_ftp)
                if math.isnan(factor_ajuste_ftp) or factor_ajuste_ftp < -100 or factor_ajuste_ftp > 100:
                    raise ValueError()
            except (TypeError, ValueError):
                raise AppError(message="El campo 'factor_ajuste_ftp' debe estar entre -100% y 100%.", code="VALIDATION_ERROR", details={"field": "factor_ajuste_ftp", "received": factor_ajuste_ftp})
            self.producto = str(producto).strip()
            self.tipo_tasa = str(tipo_tasa).strip()
            self.plazo = int(plazo)
            self.factor_ajuste_ftp = factor_ajuste_ftp
            self.user = str(user).strip()
            self.processed_date = get_current_date().strftime("%Y-%m-%d %H:%M:%S")
        except AppError:
            raise
        except Exception as e:
            raise AppError(message="Ocurrió un problema al procesar la información. Por favor revisa los datos e inténtalo nuevamente.", code="INTERNAL_ERROR", details={"exception": str(e)})

    def __repr__(self):
        return (f"VivFactorAjusteFtp(producto={self.producto!r}, tipo_tasa={self.tipo_tasa!r}, plazo={self.plazo}, factor_ajuste_ftp={self.factor_ajuste_ftp}, user={self.user!r}, processed_date={self.processed_date!r})")

    def to_dict(self) -> dict:
        """Formato esperado por ADMMPP_PR.SP_MERGE_VIV_FACTOR_AJUSTE_FTP (OPENJSON)."""
        return {"Producto": self.producto, "TipoTasa": self.tipo_tasa, "Plazo": self.plazo, "FactorAjusteFtp": self.factor_ajuste_ftp, "UserName": self.user, "ProcessedDate": self.processed_date}
