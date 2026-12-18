import math

from utils.validator import Validator
from utils.time import get_current_date
from utils.errors import AppError


class VivOpex:
    """Entidad de Opex para Vivienda (HU VIV_018). Columnas del Excel: Segmento, Línea, Rango_plazo_inferior, Rango_monto_inferior, OPEX_EA. Campos adicionales: user, processed_date."""

    def __init__(self, segmento: str, linea: str, rango_plazo_inferior: float, rango_monto_inferior: float, opex_ea: float, user: str):
        try:
            for field_name, value in [("segmento", segmento), ("linea", linea), ("user", user)]:
                try:
                    Validator.validate_non_empty(value)
                except Exception:
                    raise AppError(
                        message=f"El campo '{field_name}' es obligatorio.",
                        code="VALIDATION_ERROR",
                        details={"field": field_name, "received": value},
                    )
            try:
                rango_plazo_inferior = float(rango_plazo_inferior)
                if math.isnan(rango_plazo_inferior) or rango_plazo_inferior < 0:
                    raise ValueError()
            except (TypeError, ValueError):
                raise AppError(
                    message="El campo 'rango_plazo_inferior' debe ser un número mayor o igual a cero.",
                    code="VALIDATION_ERROR",
                    details={"field": "rango_plazo_inferior", "received": rango_plazo_inferior},
                )
            try:
                rango_monto_inferior = float(rango_monto_inferior)
                if math.isnan(rango_monto_inferior) or rango_monto_inferior < 0:
                    raise ValueError()
            except (TypeError, ValueError):
                raise AppError(
                    message="El campo 'rango_monto_inferior' debe ser un número mayor o igual a cero.",
                    code="VALIDATION_ERROR",
                    details={"field": "rango_monto_inferior", "received": rango_monto_inferior},
                )
            try:
                opex_ea = float(opex_ea)
                if math.isnan(opex_ea) or opex_ea < 0 or opex_ea > 100:
                    raise ValueError()
            except (TypeError, ValueError):
                raise AppError(
                    message="El campo 'opex_ea' debe estar entre 0% y 100%.",
                    code="VALIDATION_ERROR",
                    details={"field": "opex_ea", "received": opex_ea},
                )
            self.segmento = str(segmento).strip()
            self.linea = str(linea).strip()
            self.rango_plazo_inferior = rango_plazo_inferior
            self.rango_monto_inferior = rango_monto_inferior
            self.opex_ea = opex_ea
            self.user = str(user).strip()
            self.processed_date = get_current_date().strftime("%Y-%m-%d %H:%M:%S")
        except AppError:
            raise
        except Exception as e:
            raise AppError(
                message="Ocurrió un problema al procesar la información. Por favor revisa los datos e inténtalo nuevamente.",
                code="INTERNAL_ERROR",
                details={"exception": str(e)},
            )

    def __repr__(self):
        return (
            "VivOpex("
            f"segmento='{self.segmento}', "
            f"linea='{self.linea}', "
            f"rango_plazo_inferior={self.rango_plazo_inferior}, "
            f"rango_monto_inferior={self.rango_monto_inferior}, "
            f"opex_ea={self.opex_ea}, "
            f"user='{self.user}', "
            f"processed_date='{self.processed_date}'"
            ")"
        )

    def to_dict(self) -> dict:
        """Formato esperado por ADMMPP_PR.SP_MERGE_VIV_TASAS_OPEX (OPENJSON)."""
        return {
            "Segmento": self.segmento,
            "Linea": self.linea,
            "RangoPlazoInferior": self.rango_plazo_inferior,
            "RangoMontoInferior": self.rango_monto_inferior,
            "OpexEa": self.opex_ea,
            "UserName": self.user,
            "ProcessedDate": self.processed_date,
        }
