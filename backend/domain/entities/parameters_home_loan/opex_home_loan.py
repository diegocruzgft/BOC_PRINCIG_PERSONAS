"""Entidad de dominio del parametro OPEX Vivienda (VIV-018): una fila de ADMMPP.TBL_VIV_TASAS_OPEX. Sin SQL ni HTTP.
Real: opex.py / opex_repository.py / load_opex_params_use_case.py (no disponibles).
Mapeo fisico -> atributo (lo aplica el repositorio):
  STR_SEGMENTO -> segmento | STR_LINEA -> linea | NUM_RANGO_PLAZO_INFERIOR -> rango_plazo_inferior | NUM_RANGO_MONTO_INFERIOR -> rango_monto_inferior | NUM_OPEX_EA -> opex_ea
  DTM_FECHA_CARGUE -> fecha_cargue | STR_USUARIO_CARGUE -> usuario_cargue
Los nombres logicos son los mismos en API, caso de uso, repositorio y dominio (el contrato de la API no cambia)."""
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Optional


@dataclass
class OpexHomeLoan:
    segmento: str
    linea: str
    rango_plazo_inferior: int
    rango_monto_inferior: int
    opex_ea: Decimal
    fecha_cargue: Optional[datetime] = None   # lo asigna el repositorio al cargar
    usuario_cargue: Optional[str] = None      # lo asigna el repositorio al cargar
