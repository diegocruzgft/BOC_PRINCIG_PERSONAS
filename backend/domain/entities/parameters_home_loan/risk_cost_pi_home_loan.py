"""Entidad de dominio del parametro CoR por PI Vivienda (VIV-016): una fila de ADMMPP.TBL_VIV_COR_PI. Sin SQL ni HTTP.
Real: risk_cost_pi.py / corpi_repository.py (no disponibles); molde `corpi` de Libre Inversion (SP_MERGE_COSTOS_RIESGO_PI).
Mapeo fisico -> atributo (lo aplica el repositorio):
  STR_SEGMENTO -> segmento | STR_LINEA -> linea | NUM_RANGO_MONTO_INFERIOR -> rango_monto_inferior | NUM_RANGO_PI_INFERIOR -> rango_pi_inferior | BLN_SUBROGACION -> subrogacion | STR_ESTADO_GARANTIA -> estado_garantia | NUM_COR_PI_EA -> cor_pi_ea
  DTM_FECHA_CARGUE -> fecha_cargue | STR_USUARIO_CARGUE -> usuario_cargue
Los nombres logicos son los mismos en API, caso de uso, repositorio y dominio (el contrato de la API no cambia)."""
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Optional


@dataclass
class RiskCostPiHomeLoan:
    segmento: str
    linea: str
    rango_monto_inferior: int
    rango_pi_inferior: Decimal
    subrogacion: bool
    estado_garantia: str
    cor_pi_ea: Decimal
    fecha_cargue: Optional[datetime] = None   # lo asigna el repositorio al cargar
    usuario_cargue: Optional[str] = None      # lo asigna el repositorio al cargar
