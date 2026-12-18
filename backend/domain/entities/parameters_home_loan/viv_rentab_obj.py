import math

from utils.validator import Validator
from utils.time import get_current_date
from utils.errors import AppError


class VivRentabObj:
    """Entidad de RO para Vivienda (HU VIV_021). Columnas del Excel: Segmento, Línea, Destino, Tipo tasa, Rango_score_inferior, Rango_monto_inferior, Rango_plazo_inferior, Clúster, Rango_cluster, Rentabilidad_objetivo, Cumplimiento_RO. Campos adicionales: user, processed_date.
    Los porcentajes se guardan con su valor visible (2.35 = 2.35 %); el SP los divide entre 100."""

    def __init__(self, segmento: str, linea: str, destino: str, tipo_tasa: str, rango_score_inferior: int, rango_monto_inferior: int, rango_plazo_inferior: int, cluster: str, rango_cluster: str, rentabilidad_objetivo: float, cumplimiento_ro: float, user: str):
        try:
            for field_name, value in [("segmento", segmento), ("linea", linea), ("destino", destino), ("tipo_tasa", tipo_tasa), ("cluster", cluster), ("rango_cluster", rango_cluster), ("user", user)]:
                try:
                    Validator.validate_non_empty(value)
                except Exception:
                    raise AppError(message=f"El campo '{field_name}' es obligatorio.", code="VALIDATION_ERROR", details={"field": field_name, "received": value})
            try:
                rango_score_inferior = float(rango_score_inferior)
                if math.isnan(rango_score_inferior) or not rango_score_inferior.is_integer() or rango_score_inferior < 0 or rango_score_inferior > 1000:
                    raise ValueError()
            except (TypeError, ValueError):
                raise AppError(message="El campo 'rango_score_inferior' debe ser un número entero entre 0 y 1000.", code="VALIDATION_ERROR", details={"field": "rango_score_inferior", "received": rango_score_inferior})
            try:
                rango_monto_inferior = float(rango_monto_inferior)
                if math.isnan(rango_monto_inferior) or not rango_monto_inferior.is_integer() or rango_monto_inferior < 0 or rango_monto_inferior > 9223372036854775807:
                    raise ValueError()
            except (TypeError, ValueError):
                raise AppError(message="El campo 'rango_monto_inferior' debe ser un número entero mayor o igual a cero.", code="VALIDATION_ERROR", details={"field": "rango_monto_inferior", "received": rango_monto_inferior})
            try:
                rango_plazo_inferior = float(rango_plazo_inferior)
                if math.isnan(rango_plazo_inferior) or not rango_plazo_inferior.is_integer() or rango_plazo_inferior < 0 or rango_plazo_inferior > 1000:
                    raise ValueError()
            except (TypeError, ValueError):
                raise AppError(message="El campo 'rango_plazo_inferior' debe ser un número entero entre 0 y 1000.", code="VALIDATION_ERROR", details={"field": "rango_plazo_inferior", "received": rango_plazo_inferior})
            try:
                rentabilidad_objetivo = float(rentabilidad_objetivo)
                if math.isnan(rentabilidad_objetivo) or rentabilidad_objetivo < -100 or rentabilidad_objetivo > 100:
                    raise ValueError()
            except (TypeError, ValueError):
                raise AppError(message="El campo 'rentabilidad_objetivo' debe estar entre -100% y 100%.", code="VALIDATION_ERROR", details={"field": "rentabilidad_objetivo", "received": rentabilidad_objetivo})
            try:
                cumplimiento_ro = float(cumplimiento_ro)
                if math.isnan(cumplimiento_ro) or cumplimiento_ro < -100 or cumplimiento_ro > 100:
                    raise ValueError()
            except (TypeError, ValueError):
                raise AppError(message="El campo 'cumplimiento_ro' debe estar entre -100% y 100%.", code="VALIDATION_ERROR", details={"field": "cumplimiento_ro", "received": cumplimiento_ro})
            self.segmento = str(segmento).strip()
            self.linea = str(linea).strip()
            self.destino = str(destino).strip()
            self.tipo_tasa = str(tipo_tasa).strip()
            self.rango_score_inferior = int(rango_score_inferior)
            self.rango_monto_inferior = int(rango_monto_inferior)
            self.rango_plazo_inferior = int(rango_plazo_inferior)
            self.cluster = str(cluster).strip()
            self.rango_cluster = str(rango_cluster).strip()
            self.rentabilidad_objetivo = rentabilidad_objetivo
            self.cumplimiento_ro = cumplimiento_ro
            self.user = str(user).strip()
            self.processed_date = get_current_date().strftime("%Y-%m-%d %H:%M:%S")
        except AppError:
            raise
        except Exception as e:
            raise AppError(message="Ocurrió un problema al procesar la información. Por favor revisa los datos e inténtalo nuevamente.", code="INTERNAL_ERROR", details={"exception": str(e)})

    def __repr__(self):
        return (f"VivRentabObj(segmento={self.segmento!r}, linea={self.linea!r}, destino={self.destino!r}, tipo_tasa={self.tipo_tasa!r}, rango_score_inferior={self.rango_score_inferior}, rango_monto_inferior={self.rango_monto_inferior}, rango_plazo_inferior={self.rango_plazo_inferior}, cluster={self.cluster!r}, rango_cluster={self.rango_cluster!r}, rentabilidad_objetivo={self.rentabilidad_objetivo}, cumplimiento_ro={self.cumplimiento_ro}, user={self.user!r}, processed_date={self.processed_date!r})")

    def to_dict(self) -> dict:
        """Formato esperado por ADMMPP_PR.SP_MERGE_VIV_RENTAB_OBJ (OPENJSON)."""
        return {"Segmento": self.segmento, "Linea": self.linea, "Destino": self.destino, "TipoTasa": self.tipo_tasa, "RangoScoreInferior": self.rango_score_inferior, "RangoMontoInferior": self.rango_monto_inferior, "RangoPlazoInferior": self.rango_plazo_inferior, "Cluster": self.cluster, "RangoCluster": self.rango_cluster, "RentabilidadObjetivo": self.rentabilidad_objetivo, "CumplimientoRo": self.cumplimiento_ro, "UserName": self.user, "ProcessedDate": self.processed_date}
