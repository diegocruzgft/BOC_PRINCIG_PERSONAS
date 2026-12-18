"""Entidad de auditoria de cargues RP Actual Vivienda (fila de ADMMPP.TBL_VIV_AUD_TASAS_RNTB_PND_CT, estructura PROPUESTA).
Mapeo: NUM_ID_AUDITORIA -> id | DTM_FECHA_HORA -> fecha_hora | STR_USUARIO -> usuario | STR_RESULTADO -> resultado |
STR_NOMBRE_ARCHIVO -> nombre_archivo | NUM_REGISTROS_NUEVOS -> registros_nuevos |
NUM_REGISTROS_ANTERIORES -> registros_anteriores | STR_DETALLE -> detalle."""
from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class CurrentWeightedProfitabilityHomeLoanAudit:
    fecha_hora: datetime
    usuario: str
    resultado: str                              # EXITOSO | RECHAZADO
    nombre_archivo: Optional[str] = None
    registros_nuevos: Optional[int] = None
    registros_anteriores: Optional[int] = None
    detalle: Optional[str] = None
    id: Optional[int] = None
