import math

from utils.value_parsers import parse_bool
from utils.validator import Validator
from utils.time import get_current_date
from utils.errors import AppError


class VivCostoRiesgo:
    """Entidad de CoR por Score para Vivienda (HU VIV_015). Columnas del Excel: Segmento, Línea, Rango_plazo_inferior, Rango_monto_inferior, Rango_score_inferior, Subrogación, Estado_garantía, COR_Score_EA. Campos adicionales: user, processed_date.
    Los porcentajes se guardan con su valor visible (2.35 = 2.35 %); el SP los divide entre 100."""

    def __init__(self, segmento: str, linea: str, rango_plazo_inferior: int, rango_monto_inferior: int, rango_score_inferior: int, subrogacion: bool, estado_garantia: str, cor_score_ea: float, user: str):
        try:
            for field_name, value in [("segmento", segmento), ("linea", linea), ("estado_garantia", estado_garantia), ("user", user)]:
                try:
                    Validator.validate_non_empty(value)
                except Exception:
                    raise AppError(message=f"El campo '{field_name}' es obligatorio.", code="VALIDATION_ERROR", details={"field": field_name, "received": value})
            try:
                rango_plazo_inferior = float(rango_plazo_inferior)
                if math.isnan(rango_plazo_inferior) or not rango_plazo_inferior.is_integer() or rango_plazo_inferior < 0 or rango_plazo_inferior > 1000:
                    raise ValueError()
            except (TypeError, ValueError):
                raise AppError(message="El campo 'rango_plazo_inferior' debe ser un número entero entre 0 y 1000.", code="VALIDATION_ERROR", details={"field": "rango_plazo_inferior", "received": rango_plazo_inferior})
            try:
                rango_monto_inferior = float(rango_monto_inferior)
                if math.isnan(rango_monto_inferior) or not rango_monto_inferior.is_integer() or rango_monto_inferior < 0 or rango_monto_inferior > 9223372036854775807:
                    raise ValueError()
            except (TypeError, ValueError):
                raise AppError(message="El campo 'rango_monto_inferior' debe ser un número entero mayor o igual a cero.", code="VALIDATION_ERROR", details={"field": "rango_monto_inferior", "received": rango_monto_inferior})
            try:
                rango_score_inferior = float(rango_score_inferior)
                if math.isnan(rango_score_inferior) or not rango_score_inferior.is_integer() or rango_score_inferior < 0 or rango_score_inferior > 1000:
                    raise ValueError()
            except (TypeError, ValueError):
                raise AppError(message="El campo 'rango_score_inferior' debe ser un número entero entre 0 y 1000.", code="VALIDATION_ERROR", details={"field": "rango_score_inferior", "received": rango_score_inferior})
            subrogacion_received = subrogacion
            subrogacion, subrogacion_error = parse_bool(subrogacion)
            if subrogacion_error:
                raise AppError(message="El campo 'subrogacion' debe ser Sí o No.", code="VALIDATION_ERROR", details={"field": "subrogacion", "received": subrogacion_received})
            try:
                cor_score_ea = float(cor_score_ea)
                if math.isnan(cor_score_ea) or cor_score_ea < 0 or cor_score_ea > 100:
                    raise ValueError()
            except (TypeError, ValueError):
                raise AppError(message="El campo 'cor_score_ea' debe estar entre 0% y 100%.", code="VALIDATION_ERROR", details={"field": "cor_score_ea", "received": cor_score_ea})
            self.segmento = str(segmento).strip()
            self.linea = str(linea).strip()
            self.rango_plazo_inferior = int(rango_plazo_inferior)
            self.rango_monto_inferior = int(rango_monto_inferior)
            self.rango_score_inferior = int(rango_score_inferior)
            self.subrogacion = subrogacion
            self.estado_garantia = str(estado_garantia).strip()
            self.cor_score_ea = cor_score_ea
            self.user = str(user).strip()
            self.processed_date = get_current_date().strftime("%Y-%m-%d %H:%M:%S")
        except AppError:
            raise
        except Exception as e:
            raise AppError(message="Ocurrió un problema al procesar la información. Por favor revisa los datos e inténtalo nuevamente.", code="INTERNAL_ERROR", details={"exception": str(e)})

    def __repr__(self):
        return (f"VivCostoRiesgo(segmento={self.segmento!r}, linea={self.linea!r}, rango_plazo_inferior={self.rango_plazo_inferior}, rango_monto_inferior={self.rango_monto_inferior}, rango_score_inferior={self.rango_score_inferior}, subrogacion={self.subrogacion}, estado_garantia={self.estado_garantia!r}, cor_score_ea={self.cor_score_ea}, user={self.user!r}, processed_date={self.processed_date!r})")

    def to_dict(self) -> dict:
        """Formato esperado por ADMMPP_PR.SP_MERGE_VIV_COSTO_RIESGO (OPENJSON)."""
        return {"Segmento": self.segmento, "Linea": self.linea, "RangoPlazoInferior": self.rango_plazo_inferior, "RangoMontoInferior": self.rango_monto_inferior, "RangoScoreInferior": self.rango_score_inferior, "Subrogacion": self.subrogacion, "EstadoGarantia": self.estado_garantia, "CorScoreEa": self.cor_score_ea, "UserName": self.user, "ProcessedDate": self.processed_date}
