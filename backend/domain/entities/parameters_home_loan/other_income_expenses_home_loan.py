"""Entidad de dominio del parametro Otros ingresos y egresos Vivienda (VIV-019): una fila de ADMMPP.TBL_VIV_OTROS_ING_EGR. Sin SQL ni HTTP.
Real: other_income_expenses.py / other_income_expense_repository.py / load_other_income_expense_use_case.py (no disponibles); molde `oie` de Libre Inversion (TBL_TASAS_OTROS_ING_EGR_NAMV).
Mapeo fisico -> atributo (lo aplica el repositorio):
  STR_SEGMENTO -> segmento | STR_LINEA -> linea | NUM_RANGO_PLAZO_INFERIOR -> rango_plazo_inferior | NUM_RANGO_MONTO_INFERIOR -> rango_monto_inferior | NUM_OTROS_INGRESOS_EGRESOS_EA -> otros_ingresos_egresos_ea
  DTM_FECHA_CARGUE -> fecha_cargue | STR_USUARIO_CARGUE -> usuario_cargue
Los nombres logicos son los mismos en API, caso de uso, repositorio y dominio (el contrato de la API no cambia)."""
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Optional


@dataclass
class OtherIncomeExpensesHomeLoan:
    segmento: str
    linea: str
    rango_plazo_inferior: int
    rango_monto_inferior: int
    otros_ingresos_egresos_ea: Decimal
    fecha_cargue: Optional[datetime] = None   # lo asigna el repositorio al cargar
    usuario_cargue: Optional[str] = None      # lo asigna el repositorio al cargar
