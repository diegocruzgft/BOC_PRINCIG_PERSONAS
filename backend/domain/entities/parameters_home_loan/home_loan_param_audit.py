"""Entidad de auditoria de cargues (y ediciones) de los parametros de Vivienda: una fila de TBL_VIV_AUDITORIA_TASAS_OPEX
(VIV_018) o de la TBL_VIV_AUD_<PARAM> de cada parametro de la Ola 2. Estructura PROPUESTA igual para todos (hasta conocer el DDL
real de TBL_CONFIG_AUDITORIA_PARAMETROS); por eso una sola entidad.
Mapeo: NUM_ID_AUDITORIA -> id | DTM_FECHA_HORA -> fecha_hora | STR_USUARIO -> usuario | STR_RESULTADO -> resultado |
STR_NOMBRE_ARCHIVO -> nombre_archivo | NUM_REGISTROS_NUEVOS -> registros_nuevos |
NUM_REGISTROS_ANTERIORES -> registros_anteriores | STR_DETALLE -> detalle."""
from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class HomeLoanParamAudit:
    fecha_hora: datetime
    usuario: str
    resultado: str                              # EXITOSO | RECHAZADO | EDICION (solo VIV_014)
    nombre_archivo: Optional[str] = None
    registros_nuevos: Optional[int] = None
    registros_anteriores: Optional[int] = None
    detalle: Optional[str] = None
    id: Optional[int] = None
