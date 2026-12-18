"""Entidad de dominio del parametro Factor Ajuste FTP Vivienda (VIV-014): una fila de ADMMPP.TBL_VIV_FACTOR_AJUSTE_FTP. Sin SQL ni HTTP.
Real: ftp_rate.py / ftp_rate_repository.py / load_ftp_params_use_case.py (no disponibles); molde `ftp` de Libre Inversion (SP_MERGE_TASAS_FTP).
Mapeo fisico -> atributo (lo aplica el repositorio):
  STR_PRODUCTO -> producto | STR_TIPO_TASA -> tipo_tasa | NUM_PLAZO -> plazo | NUM_FACTOR_AJUSTE_FTP -> factor_ajuste_ftp
  DTM_FECHA_CARGUE -> fecha_cargue | STR_USUARIO_CARGUE -> usuario_cargue
Los nombres logicos son los mismos en API, caso de uso, repositorio y dominio (el contrato de la API no cambia)."""
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Optional


@dataclass
class FtpRateHomeLoan:
    producto: str
    tipo_tasa: str
    plazo: int
    factor_ajuste_ftp: Decimal
    fecha_cargue: Optional[datetime] = None   # lo asigna el repositorio al cargar
    usuario_cargue: Optional[str] = None      # lo asigna el repositorio al cargar
