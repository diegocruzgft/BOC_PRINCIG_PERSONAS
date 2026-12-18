import math

from utils.validator import Validator
from utils.time import get_current_date
from utils.errors import AppError


class VivRpActual:
    """Entidad de RP Actual para Vivienda (HU VIV_020). Columnas del Excel: Segmento, Línea, Rango_inferior_RP_actual, Clúster,
    Rango_cluster, Piso_RP_actual, Techo_RP_actual, Parametro_ponderacion_portafolio_actual, Parametro_ponderacion_portafolio_nuevo.
    Campos adicionales: user, processed_date. Los porcentajes se reciben como valor visible (12,5 % = 12.5); el SP divide entre 100."""

    def __init__(self, segmento: str, linea: str, rango_inferior_rp_actual: float, cluster: str, rango_cluster: str, piso_rp_actual: float,
                 techo_rp_actual: float, pond_portafolio_actual: float, pond_portafolio_nuevo: float, user: str):
        try:
            for field_name, value in [("segmento", segmento), ("linea", linea), ("cluster", cluster), ("rango_cluster", rango_cluster), ("user", user)]:
                try:
                    Validator.validate_non_empty(value)
                except Exception:
                    raise AppError(message=f"El campo '{field_name}' es obligatorio.", code="VALIDATION_ERROR", details={"field": field_name, "received": value})
            try:
                rango_inferior_rp_actual = float(rango_inferior_rp_actual)
                if math.isnan(rango_inferior_rp_actual) or rango_inferior_rp_actual < -9999999999 or rango_inferior_rp_actual > 100:
                    raise ValueError()
            except (TypeError, ValueError):
                raise AppError(message="El campo 'rango_inferior_rp_actual' debe estar entre -9999999999% y 100%.", code="VALIDATION_ERROR", details={"field": "rango_inferior_rp_actual", "received": rango_inferior_rp_actual})
            try:
                piso_rp_actual = float(piso_rp_actual)
                if math.isnan(piso_rp_actual) or piso_rp_actual < -100 or piso_rp_actual > 100:
                    raise ValueError()
            except (TypeError, ValueError):
                raise AppError(message="El campo 'piso_rp_actual' debe estar entre -100% y 100%.", code="VALIDATION_ERROR", details={"field": "piso_rp_actual", "received": piso_rp_actual})
            try:
                techo_rp_actual = float(techo_rp_actual)
                if math.isnan(techo_rp_actual) or techo_rp_actual < 0 or techo_rp_actual > 100:
                    raise ValueError()
            except (TypeError, ValueError):
                raise AppError(message="El campo 'techo_rp_actual' debe estar entre 0% y 100%.", code="VALIDATION_ERROR", details={"field": "techo_rp_actual", "received": techo_rp_actual})
            try:
                pond_portafolio_actual = float(pond_portafolio_actual)
                if math.isnan(pond_portafolio_actual) or pond_portafolio_actual < 0 or pond_portafolio_actual > 100:
                    raise ValueError()
            except (TypeError, ValueError):
                raise AppError(message="El campo 'pond_portafolio_actual' debe estar entre 0% y 100%.", code="VALIDATION_ERROR", details={"field": "pond_portafolio_actual", "received": pond_portafolio_actual})
            try:
                pond_portafolio_nuevo = float(pond_portafolio_nuevo)
                if math.isnan(pond_portafolio_nuevo) or pond_portafolio_nuevo < 0 or pond_portafolio_nuevo > 100:
                    raise ValueError()
            except (TypeError, ValueError):
                raise AppError(message="El campo 'pond_portafolio_nuevo' debe estar entre 0% y 100%.", code="VALIDATION_ERROR", details={"field": "pond_portafolio_nuevo", "received": pond_portafolio_nuevo})
            self.segmento = str(segmento).strip()
            self.linea = str(linea).strip()
            self.rango_inferior_rp_actual = rango_inferior_rp_actual
            self.cluster = str(cluster).strip()
            self.rango_cluster = str(rango_cluster).strip()
            self.piso_rp_actual = piso_rp_actual
            self.techo_rp_actual = techo_rp_actual
            self.pond_portafolio_actual = pond_portafolio_actual
            self.pond_portafolio_nuevo = pond_portafolio_nuevo
            self.user = str(user).strip()
            self.processed_date = get_current_date().strftime("%Y-%m-%d %H:%M:%S")
        except AppError:
            raise
        except Exception as e:
            raise AppError(message="Ocurrió un problema al procesar la información. Por favor revisa los datos e inténtalo nuevamente.", code="INTERNAL_ERROR", details={"exception": str(e)})

    def __repr__(self):
        return (
            "VivRpActual("
            f"segmento='{self.segmento}', "
            f"linea='{self.linea}', "
            f"rango_inferior_rp_actual={self.rango_inferior_rp_actual}, "
            f"cluster='{self.cluster}', "
            f"rango_cluster='{self.rango_cluster}', "
            f"piso_rp_actual={self.piso_rp_actual}, "
            f"techo_rp_actual={self.techo_rp_actual}, "
            f"pond_portafolio_actual={self.pond_portafolio_actual}, "
            f"pond_portafolio_nuevo={self.pond_portafolio_nuevo}, "
            f"user='{self.user}', "
            f"processed_date='{self.processed_date}'"
            ")"
        )

    def to_dict(self) -> dict:
        """Formato esperado por ADMMPP_PR.SP_MERGE_VIV_TASAS_RNTB_PND_CT (OPENJSON)."""
        return {
            "Segmento": self.segmento,
            "Linea": self.linea,
            "RangoInferiorRpActual": self.rango_inferior_rp_actual,
            "Cluster": self.cluster,
            "RangoCluster": self.rango_cluster,
            "PisoRpActual": self.piso_rp_actual,
            "TechoRpActual": self.techo_rp_actual,
            "PondPortafolioActual": self.pond_portafolio_actual,
            "PondPortafolioNuevo": self.pond_portafolio_nuevo,
            "UserName": self.user,
            "ProcessedDate": self.processed_date,
        }
