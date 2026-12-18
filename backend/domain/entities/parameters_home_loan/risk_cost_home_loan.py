"""Entidad de dominio del parametro CoR por Score Vivienda (VIV-015): una fila de ADMMPP.TBL_VIV_COR_SCORE. Sin SQL ni HTTP.
Real: risk_cost.py / cor_repository.py / load_cor_params_use_case.py (no disponibles); molde `cor` de Libre Inversion (SP_MERGE_COSTOS_RIESGO).
Mapeo fisico -> atributo (lo aplica el repositorio):
  STR_SEGMENTO -> segmento | STR_LINEA -> linea | NUM_RANGO_PLAZO_INFERIOR -> rango_plazo_inferior | NUM_RANGO_MONTO_INFERIOR -> rango_monto_inferior | NUM_RANGO_SCORE_INFERIOR -> rango_score_inferior | BLN_SUBROGACION -> subrogacion | STR_ESTADO_GARANTIA -> estado_garantia | NUM_COR_SCORE_EA -> cor_score_ea
  DTM_FECHA_CARGUE -> fecha_cargue | STR_USUARIO_CARGUE -> usuario_cargue
Los nombres logicos son los mismos en API, caso de uso, repositorio y dominio (el contrato de la API no cambia)."""
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Optional


@dataclass
class RiskCostHomeLoan:
    segmento: str
    linea: str
    rango_plazo_inferior: int
    rango_monto_inferior: int
    rango_score_inferior: int
    subrogacion: bool
    estado_garantia: str
    cor_score_ea: Decimal
    fecha_cargue: Optional[datetime] = None   # lo asigna el repositorio al cargar
    usuario_cargue: Optional[str] = None      # lo asigna el repositorio al cargar
