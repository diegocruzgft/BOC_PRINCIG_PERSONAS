import math

from utils.errors import AppError
from utils.time import get_current_date
from utils.validator import Validator


class TasasSegEspeciales:
    """Entidad de cargue de Tasas segmentos especiales (HU TO_114). Columnas del Excel: SEGMENTO ESPECIAL, SEGMENTO, DESTINO,
    SEGURO CUOTA PROTEGIDA, SEGURO VIVE LA VIDA, TASA ESPECIAL MV, FECHA VIGENCIA, ESTADO. Campos adicionales: user, processed_date.
    La tasa se valida como numero >= 0 y se envia tal cual (el SP quita % y coma, sin dividir entre 100: Q-114-2)."""

    def __init__(self, segmento_especial: str, segmento: str, destino: str, seguro_cuota_protegida: str, seguro_vive_la_vida: str,
                 tasa_especial_mv: float, fecha_vigencia: str, estado: str, user: str):
        try:
            for field_name, value in [("segmento_especial", segmento_especial), ("segmento", segmento), ("destino", destino),
                                      ("seguro_cuota_protegida", seguro_cuota_protegida), ("seguro_vive_la_vida", seguro_vive_la_vida),
                                      ("fecha_vigencia", fecha_vigencia), ("estado", estado), ("user", user)]:
                try:
                    Validator.validate_non_empty(value)
                except Exception:
                    raise AppError(message=f"El campo '{field_name}' es obligatorio.", code="VALIDATION_ERROR",
                                   details={"field": field_name, "received": value})
            try:
                received = tasa_especial_mv
                if isinstance(tasa_especial_mv, str):
                    tasa_especial_mv = tasa_especial_mv.replace("%", "").replace(",", ".").strip()
                tasa_especial_mv = float(tasa_especial_mv)
                if not math.isfinite(tasa_especial_mv) or tasa_especial_mv < 0:
                    raise ValueError()
            except (TypeError, ValueError):
                raise AppError(message="El campo 'tasa_especial_mv' debe ser un número mayor o igual a cero.", code="VALIDATION_ERROR",
                               details={"field": "tasa_especial_mv", "received": received})
            self.segmento_especial = str(segmento_especial).strip()
            self.segmento = str(segmento).strip()
            self.destino = str(destino).strip()
            self.seguro_cuota_protegida = str(seguro_cuota_protegida).strip()
            self.seguro_vive_la_vida = str(seguro_vive_la_vida).strip()
            self.tasa_especial_mv = tasa_especial_mv
            self.fecha_vigencia = str(fecha_vigencia).strip()
            self.estado = str(estado).strip()
            self.user = str(user).strip()
            self.processed_date = get_current_date().strftime("%Y-%m-%d %H:%M:%S")
        except AppError:
            raise
        except Exception as e:
            raise AppError(message="Ocurrió un problema al procesar la información. Por favor revisa los datos e inténtalo nuevamente.",
                           code="INTERNAL_ERROR", details={"exception": str(e)})

    def __repr__(self):
        return ("TasasSegEspeciales(" f"segmento_especial='{self.segmento_especial}', " f"segmento='{self.segmento}', "
                f"destino='{self.destino}', " f"seguro_cuota_protegida='{self.seguro_cuota_protegida}', "
                f"seguro_vive_la_vida='{self.seguro_vive_la_vida}', " f"tasa_especial_mv={self.tasa_especial_mv}, "
                f"fecha_vigencia='{self.fecha_vigencia}', " f"estado='{self.estado}', " f"user='{self.user}', "
                f"processed_date='{self.processed_date}'" ")")

    def to_dict(self) -> dict:
        """Formato esperado por ADMMPP_PR.SP_MERGE_TASAS_SEG_ESPECIALES (OPENJSON; sustituto de sandbox del SP real)."""
        return {"SegmentoEspecial": self.segmento_especial, "Segmento": self.segmento, "Destino": self.destino,
                "SeguroCuotaProtegida": self.seguro_cuota_protegida, "SeguroViveLaVida": self.seguro_vive_la_vida,
                "TasaEspecialMv": self.tasa_especial_mv, "FechaVigencia": self.fecha_vigencia, "Estado": self.estado,
                "UserName": self.user, "ProcessedDate": self.processed_date}
