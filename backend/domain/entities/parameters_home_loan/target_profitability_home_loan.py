"""Entidad de dominio del parametro RO Vivienda (VIV-021): una fila de ADMMPP.TBL_VIV_RENTAB_OBJ. Sin SQL ni HTTP.
Real: target_profitability.py + compliance_target_profitability.py / targetProfitability_repository.py + complianceTargetProfitability_repository.py / load_targetProfitability_params_use_case.py (no disponibles); moldes `tp` y `ctp` de Libre Inversion (SP_MERGE_TASAS_RENTABILIDAD_OBJ).
Mapeo fisico -> atributo (lo aplica el repositorio):
  STR_SEGMENTO -> segmento | STR_LINEA -> linea | STR_DESTINO -> destino | STR_TIPO_TASA -> tipo_tasa | NUM_RANGO_SCORE_INFERIOR -> rango_score_inferior | NUM_RANGO_MONTO_INFERIOR -> rango_monto_inferior | NUM_RANGO_PLAZO_INFERIOR -> rango_plazo_inferior | STR_CLUSTER -> cluster | STR_RANGO_CLUSTER -> rango_cluster | NUM_RENTABILIDAD_OBJETIVO -> rentabilidad_objetivo | NUM_CUMPLIMIENTO_RO -> cumplimiento_ro
  DTM_FECHA_CARGUE -> fecha_cargue | STR_USUARIO_CARGUE -> usuario_cargue
Los nombres logicos son los mismos en API, caso de uso, repositorio y dominio (el contrato de la API no cambia)."""
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Optional


@dataclass
class TargetProfitabilityHomeLoan:
    segmento: str
    linea: str
    destino: str
    tipo_tasa: str
    rango_score_inferior: int
    rango_monto_inferior: int
    rango_plazo_inferior: int
    cluster: str
    rango_cluster: str
    rentabilidad_objetivo: Decimal
    cumplimiento_ro: Decimal
    fecha_cargue: Optional[datetime] = None   # lo asigna el repositorio al cargar
    usuario_cargue: Optional[str] = None      # lo asigna el repositorio al cargar
