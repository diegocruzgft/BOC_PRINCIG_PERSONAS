"""Entidad de dominio de TO_117: un valor cargado de un parametro de valor unico (fila del historico que devuelve get-audit).
Mapeo fisico (ADMMPP.TBL_HIST_VALOR_UNICO, sandbox) -> atributo: STR_PRODUCTO -> producto | STR_USUARIO -> usuario |
DTM_FECHA_CARGUE -> fecha_cargue (UTC) | NUM_VALOR -> valor. Sin SQL ni HTTP."""
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Union


@dataclass
class ParameterValueAudit:
    producto: str
    usuario: str
    fecha_cargue: datetime          # UTC, sin zona
    valor: Union[Decimal, float, int]
