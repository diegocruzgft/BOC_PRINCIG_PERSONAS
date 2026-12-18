import math

from utils.validator import Validator
from utils.time import get_current_date
from utils.errors import AppError


class VivOtrosIngEgr:
    """Entidad de Otros ingresos y egresos para Vivienda (HU VIV_019). Columnas del Excel: Segmento, Línea, Rango_plazo_inferior, Rango_monto_inferior, Otros_ingresos_y_egresos_EA. Campo adicional del sandbox: producto (producto fijo de la HU, lo agrega el caso de uso porque el SP valida el plazo contra él). Campos adicionales: user, processed_date.
    Los porcentajes se guardan con su valor visible (2.35 = 2.35 %); el SP los divide entre 100."""

    def __init__(self, segmento: str, linea: str, rango_plazo_inferior: int, rango_monto_inferior: int, otros_ingresos_egresos_ea: float, producto: str, user: str):
        try:
            for field_name, value in [("segmento", segmento), ("linea", linea), ("producto", producto), ("user", user)]:
                try:
                    Validator.validate_non_empty(value)
                except Exception:
                    raise AppError(message=f"El campo '{field_name}' es obligatorio.", code="VALIDATION_ERROR", details={"field": field_name, "received": value})
            try:
                rango_plazo_inferior = float(rango_plazo_inferior)
                if math.isnan(rango_plazo_inferior) or not rango_plazo_inferior.is_integer() or rango_plazo_inferior < 1 or rango_plazo_inferior > 2147483647:
                    raise ValueError()
            except (TypeError, ValueError):
                raise AppError(message="El campo 'rango_plazo_inferior' debe ser un número entero mayor a cero.", code="VALIDATION_ERROR", details={"field": "rango_plazo_inferior", "received": rango_plazo_inferior})
            try:
                rango_monto_inferior = float(rango_monto_inferior)
                if math.isnan(rango_monto_inferior) or not rango_monto_inferior.is_integer() or rango_monto_inferior < 0 or rango_monto_inferior > 9223372036854775807:
                    raise ValueError()
            except (TypeError, ValueError):
                raise AppError(message="El campo 'rango_monto_inferior' debe ser un número entero mayor o igual a cero.", code="VALIDATION_ERROR", details={"field": "rango_monto_inferior", "received": rango_monto_inferior})
            try:
                otros_ingresos_egresos_ea = float(otros_ingresos_egresos_ea)
                if math.isnan(otros_ingresos_egresos_ea) or otros_ingresos_egresos_ea < -100 or otros_ingresos_egresos_ea > 100:
                    raise ValueError()
            except (TypeError, ValueError):
                raise AppError(message="El campo 'otros_ingresos_egresos_ea' debe estar entre -100% y 100%.", code="VALIDATION_ERROR", details={"field": "otros_ingresos_egresos_ea", "received": otros_ingresos_egresos_ea})
            self.segmento = str(segmento).strip()
            self.linea = str(linea).strip()
            self.rango_plazo_inferior = int(rango_plazo_inferior)
            self.rango_monto_inferior = int(rango_monto_inferior)
            self.otros_ingresos_egresos_ea = otros_ingresos_egresos_ea
            self.producto = str(producto).strip()
            self.user = str(user).strip()
            self.processed_date = get_current_date().strftime("%Y-%m-%d %H:%M:%S")
        except AppError:
            raise
        except Exception as e:
            raise AppError(message="Ocurrió un problema al procesar la información. Por favor revisa los datos e inténtalo nuevamente.", code="INTERNAL_ERROR", details={"exception": str(e)})

    def __repr__(self):
        return (f"VivOtrosIngEgr(segmento={self.segmento!r}, linea={self.linea!r}, rango_plazo_inferior={self.rango_plazo_inferior}, rango_monto_inferior={self.rango_monto_inferior}, otros_ingresos_egresos_ea={self.otros_ingresos_egresos_ea}, producto={self.producto!r}, user={self.user!r}, processed_date={self.processed_date!r})")

    def to_dict(self) -> dict:
        """Formato esperado por ADMMPP_PR.SP_MERGE_VIV_OTROS_ING_EGR (OPENJSON)."""
        return {"Segmento": self.segmento, "Linea": self.linea, "RangoPlazoInferior": self.rango_plazo_inferior, "RangoMontoInferior": self.rango_monto_inferior, "OtrosIngresosEgresosEa": self.otros_ingresos_egresos_ea, "Producto": self.producto, "UserName": self.user, "ProcessedDate": self.processed_date}
