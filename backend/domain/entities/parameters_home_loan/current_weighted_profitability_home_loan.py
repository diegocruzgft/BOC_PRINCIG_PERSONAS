"""Entidad de dominio del parametro RP Actual Vivienda (fila de ADMMPP.TBL_VIV_TASAS_RENTAB_POND_ACT). Sin SQL ni HTTP.
Equivalente Vivienda de la entidad real current_weighted_profitability.py (cwp de Libre Inversion) mas Linea.
Mapeo fisico -> atributo (lo aplica el repositorio):
  STR_SEGMENTO -> segmento | STR_LINEA -> linea | NUM_RANGO_INFERIOR_RP_ACTUAL -> rango_inferior | STR_CLUSTER -> cluster
  STR_RANGO_CLUSTER -> rango_cluster | NUM_PISO_RP_ACTUAL -> piso | NUM_TECHO_RP_ACTUAL -> techo
  NUM_POND_PORTAFOLIO_ACTUAL -> pond_actual | NUM_POND_PORTAFOLIO_NUEVO -> pond_nuevo
  DTM_FECHA_CARGUE -> fecha_cargue | STR_USUARIO_CARGUE -> usuario_cargue
Los nombres logicos son los mismos en API, caso de uso, repositorio y dominio (el contrato de la API no cambia)."""
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Optional


@dataclass
class CurrentWeightedProfitabilityHomeLoan:
    segmento: str
    linea: str
    rango_inferior: Decimal
    cluster: str
    rango_cluster: str
    piso: Decimal
    techo: Decimal
    pond_actual: Decimal
    pond_nuevo: Decimal
    fecha_cargue: Optional[datetime] = None   # lo asigna el repositorio al cargar
    usuario_cargue: Optional[str] = None      # lo asigna el repositorio al cargar
