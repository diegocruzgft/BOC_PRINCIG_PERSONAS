import math

from utils.value_parsers import parse_bool
from utils.validator import Validator
from utils.time import get_current_date
from utils.errors import AppError


class VivCostoRiesgoPi:
    """Entidad de CoR por PI para Vivienda (HU VIV_016). Columnas del Excel: Segmento, Línea, Rango_monto_inferior, Rango_PI_inferior, Subrogación, Estado_garantía, COR_PI_EA. Campos adicionales: user, processed_date.
    Los porcentajes se guardan con su valor visible (2.35 = 2.35 %); el SP los divide entre 100."""

    def __init__(self, segmento: str, linea: str, rango_monto_inferior: int, rango_pi_inferior: float, subrogacion: bool, estado_garantia: str, cor_pi_ea: float, user: str):
        try:
            for field_name, value in [("segmento", segmento), ("linea", linea), ("estado_garantia", estado_garantia), ("user", user)]:
                try:
                    Validator.validate_non_empty(value)
                except Exception:
                    raise AppError(message=f"El campo '{field_name}' es obligatorio.", code="VALIDATION_ERROR", details={"field": field_name, "received": value})
            try:
                rango_monto_inferior = float(rango_monto_inferior)
                if math.isnan(rango_monto_inferior) or not rango_monto_inferior.is_integer() or rango_monto_inferior < 0 or rango_monto_inferior > 9223372036854775807:
                    raise ValueError()
            except (TypeError, ValueError):
                raise AppError(message="El campo 'rango_monto_inferior' debe ser un número entero mayor o igual a cero.", code="VALIDATION_ERROR", details={"field": "rango_monto_inferior", "received": rango_monto_inferior})
            try:
                rango_pi_inferior = float(rango_pi_inferior)
                if math.isnan(rango_pi_inferior) or rango_pi_inferior < 0 or rango_pi_inferior > 100:
                    raise ValueError()
            except (TypeError, ValueError):
                raise AppError(message="El campo 'rango_pi_inferior' debe estar entre 0% y 100%.", code="VALIDATION_ERROR", details={"field": "rango_pi_inferior", "received": rango_pi_inferior})
            subrogacion_received = subrogacion
            subrogacion, subrogacion_error = parse_bool(subrogacion)
            if subrogacion_error:
                raise AppError(message="El campo 'subrogacion' debe ser Sí o No.", code="VALIDATION_ERROR", details={"field": "subrogacion", "received": subrogacion_received})
            try:
                cor_pi_ea = float(cor_pi_ea)
                if math.isnan(cor_pi_ea) or cor_pi_ea < 0 or cor_pi_ea > 100:
                    raise ValueError()
            except (TypeError, ValueError):
                raise AppError(message="El campo 'cor_pi_ea' debe estar entre 0% y 100%.", code="VALIDATION_ERROR", details={"field": "cor_pi_ea", "received": cor_pi_ea})
            self.segmento = str(segmento).strip()
            self.linea = str(linea).strip()
            self.rango_monto_inferior = int(rango_monto_inferior)
            self.rango_pi_inferior = rango_pi_inferior
            self.subrogacion = subrogacion
            self.estado_garantia = str(estado_garantia).strip()
            self.cor_pi_ea = cor_pi_ea
            self.user = str(user).strip()
            self.processed_date = get_current_date().strftime("%Y-%m-%d %H:%M:%S")
        except AppError:
            raise
        except Exception as e:
            raise AppError(message="Ocurrió un problema al procesar la información. Por favor revisa los datos e inténtalo nuevamente.", code="INTERNAL_ERROR", details={"exception": str(e)})

    def __repr__(self):
        return (f"VivCostoRiesgoPi(segmento={self.segmento!r}, linea={self.linea!r}, rango_monto_inferior={self.rango_monto_inferior}, rango_pi_inferior={self.rango_pi_inferior}, subrogacion={self.subrogacion}, estado_garantia={self.estado_garantia!r}, cor_pi_ea={self.cor_pi_ea}, user={self.user!r}, processed_date={self.processed_date!r})")

    def to_dict(self) -> dict:
        """Formato esperado por ADMMPP_PR.SP_MERGE_VIV_COSTO_RIESGO_PI (OPENJSON)."""
        return {"Segmento": self.segmento, "Linea": self.linea, "RangoMontoInferior": self.rango_monto_inferior, "RangoPiInferior": self.rango_pi_inferior, "Subrogacion": self.subrogacion, "EstadoGarantia": self.estado_garantia, "CorPiEa": self.cor_pi_ea, "UserName": self.user, "ProcessedDate": self.processed_date}
