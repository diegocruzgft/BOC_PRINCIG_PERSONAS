import math

from utils.validator import Validator
from utils.time import get_current_date
from utils.errors import AppError


class VivAjuCumplmntRo:
    """Entidad de Ajuste Cumplimiento RO para Vivienda (HU VIV_022). Columnas del Excel: Segmento, Línea, Destino, Tipo tasa, Cluster, Rango_cluster, Ajuste_Cumplimiento_RO. Campos adicionales: user, processed_date.
    Los porcentajes se guardan con su valor visible (2.35 = 2.35 %); el SP los divide entre 100."""

    def __init__(self, segmento: str, linea: str, destino: str, tipo_tasa: str, cluster: str, rango_cluster: str, ajuste_cumplimiento_ro: float, user: str):
        try:
            for field_name, value in [("segmento", segmento), ("linea", linea), ("destino", destino), ("tipo_tasa", tipo_tasa), ("cluster", cluster), ("rango_cluster", rango_cluster), ("user", user)]:
                try:
                    Validator.validate_non_empty(value)
                except Exception:
                    raise AppError(message=f"El campo '{field_name}' es obligatorio.", code="VALIDATION_ERROR", details={"field": field_name, "received": value})
            try:
                ajuste_cumplimiento_ro = float(ajuste_cumplimiento_ro)
                if math.isnan(ajuste_cumplimiento_ro) or ajuste_cumplimiento_ro < -100 or ajuste_cumplimiento_ro > 100:
                    raise ValueError()
            except (TypeError, ValueError):
                raise AppError(message="El campo 'ajuste_cumplimiento_ro' debe estar entre -100% y 100%.", code="VALIDATION_ERROR", details={"field": "ajuste_cumplimiento_ro", "received": ajuste_cumplimiento_ro})
            self.segmento = str(segmento).strip()
            self.linea = str(linea).strip()
            self.destino = str(destino).strip()
            self.tipo_tasa = str(tipo_tasa).strip()
            self.cluster = str(cluster).strip()
            self.rango_cluster = str(rango_cluster).strip()
            self.ajuste_cumplimiento_ro = ajuste_cumplimiento_ro
            self.user = str(user).strip()
            self.processed_date = get_current_date().strftime("%Y-%m-%d %H:%M:%S")
        except AppError:
            raise
        except Exception as e:
            raise AppError(message="Ocurrió un problema al procesar la información. Por favor revisa los datos e inténtalo nuevamente.", code="INTERNAL_ERROR", details={"exception": str(e)})

    def __repr__(self):
        return (f"VivAjuCumplmntRo(segmento={self.segmento!r}, linea={self.linea!r}, destino={self.destino!r}, tipo_tasa={self.tipo_tasa!r}, cluster={self.cluster!r}, rango_cluster={self.rango_cluster!r}, ajuste_cumplimiento_ro={self.ajuste_cumplimiento_ro}, user={self.user!r}, processed_date={self.processed_date!r})")

    def to_dict(self) -> dict:
        """Formato esperado por ADMMPP_PR.SP_MERGE_VIV_AJU_CUMPLMNT_RO (OPENJSON)."""
        return {"Segmento": self.segmento, "Linea": self.linea, "Destino": self.destino, "TipoTasa": self.tipo_tasa, "Cluster": self.cluster, "RangoCluster": self.rango_cluster, "AjusteCumplimientoRo": self.ajuste_cumplimiento_ro, "UserName": self.user, "ProcessedDate": self.processed_date}
