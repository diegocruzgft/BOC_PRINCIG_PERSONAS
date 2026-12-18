"""Entidad de dominio del parametro Cumplimiento RO Vivienda (Ajuste) (VIV-022): una fila de ADMMPP.TBL_VIV_AJU_CUMPLMNT_RO. Sin SQL ni HTTP.
Real: adjustment_compliance_target_profitability.py / adjustmentComplianceTargetProfitability_repository.py (no disponibles); molde `actp` de Libre Inversion (SP_MERGE_TASAS_AJU_CUMPLMNT_RO).
Mapeo fisico -> atributo (lo aplica el repositorio):
  STR_SEGMENTO -> segmento | STR_LINEA -> linea | STR_DESTINO -> destino | STR_TIPO_TASA -> tipo_tasa | STR_CLUSTER -> cluster | STR_RANGO_CLUSTER -> rango_cluster | NUM_AJUSTE_CUMPLIMIENTO_RO -> ajuste_cumplimiento_ro
  DTM_FECHA_CARGUE -> fecha_cargue | STR_USUARIO_CARGUE -> usuario_cargue
Los nombres logicos son los mismos en API, caso de uso, repositorio y dominio (el contrato de la API no cambia)."""
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Optional


@dataclass
class AdjustmentComplianceTargetProfitabilityHomeLoan:
    segmento: str
    linea: str
    destino: str
    tipo_tasa: str
    cluster: str
    rango_cluster: str
    ajuste_cumplimiento_ro: Decimal
    fecha_cargue: Optional[datetime] = None   # lo asigna el repositorio al cargar
    usuario_cargue: Optional[str] = None      # lo asigna el repositorio al cargar
