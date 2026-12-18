from utils.errors import AppError
from utils.time import get_current_date
from utils.validator import Validator


class PlantaComercial:
    """Entidad de cargue de Planta comercial (HU TO_116). Columnas del Excel: CÓDIGO DEL COMERCIAL, USUARIO COMERCIAL ORIGINADOR,
    ZONA COMERCIAL. Campos adicionales: user, processed_date. Los tres campos del Excel son obligatorios (paso 4 del SP). El Código
    duplicado (sin mayusculas ni espacios) lo rechaza el SP SP_INSERT_PLANTA_COMERCIAL, no esta entidad."""

    def __init__(self, codigo: str, usuario_comercial_originador: str, zona_comercial: str, user: str):
        try:
            for field_name, value in [("codigo", codigo), ("usuario_comercial_originador", usuario_comercial_originador),
                                      ("zona_comercial", zona_comercial), ("user", user)]:
                try:
                    Validator.validate_non_empty(value)
                except Exception:
                    raise AppError(message=f"El campo '{field_name}' es obligatorio.", code="VALIDATION_ERROR",
                                   details={"field": field_name, "received": value})
            self.codigo = str(codigo).strip()
            self.usuario_comercial_originador = str(usuario_comercial_originador).strip()
            self.zona_comercial = str(zona_comercial).strip()
            self.user = str(user).strip()
            self.processed_date = get_current_date().strftime("%Y-%m-%d %H:%M:%S")
        except AppError:
            raise
        except Exception as e:
            raise AppError(message="Ocurrió un problema al procesar la información. Por favor revisa los datos e inténtalo nuevamente.",
                           code="INTERNAL_ERROR", details={"exception": str(e)})

    def __repr__(self):
        return ("PlantaComercial(" f"codigo='{self.codigo}', " f"usuario_comercial_originador='{self.usuario_comercial_originador}', "
                f"zona_comercial='{self.zona_comercial}', " f"user='{self.user}', " f"processed_date='{self.processed_date}'" ")")

    def to_dict(self) -> dict:
        """Formato esperado por el SP de planta comercial (OPENJSON): Codigo, UsuarioComercialOriginador, ZonaComercial, UserName,
        ProcessedDate (mismas propiedades en SP_MERGE_PLANTA_COMERCIAL, sustituto de sandbox de SP_INSERT_PLANTA_COMERCIAL)."""
        return {"Codigo": self.codigo, "UsuarioComercialOriginador": self.usuario_comercial_originador,
                "ZonaComercial": self.zona_comercial, "UserName": self.user, "ProcessedDate": self.processed_date}
