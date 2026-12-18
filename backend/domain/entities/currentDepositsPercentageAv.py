"""Entidad de dominio del parametro % disponibilidad de depositos actuales (TO_113): un cargue del valor unico. Sin SQL ni HTTP.
Nombre y archivo reutilizados del dominio real (currentDepositsPercentageAv.py); aqui solo se declaran los atributos que usa la HU.
En el banco la tabla es TBL_PORCENTAJE_DEPOSITOS_ACT (DDL no disponible); el sandbox usa ADMMPP.TBL_PORC_DEPOSITOS_ACT_SANDBOX.
Mapeo fisico -> atributo (lo aplica el repositorio, ver dependencies.py):
  NUM_ID_CARGUE -> id | NUM_VALOR -> valor | STR_USUARIO_CARGUE -> usuario_cargue | DTM_FECHA_CARGUE -> fecha_cargue"""
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Optional


@dataclass
class CurrentDepositsPercentageAv:
    valor: Decimal
    usuario_cargue: str
    fecha_cargue: Optional[datetime] = None   # UTC; lo asigna la base (DEFAULT SYSUTCDATETIME)
    id: Optional[int] = None                  # lo asigna la base (IDENTITY)
