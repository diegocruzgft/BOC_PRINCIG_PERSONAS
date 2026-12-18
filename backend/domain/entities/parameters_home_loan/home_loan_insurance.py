"""Entidad de dominio del parametro Seguros Vivienda de VIV_023 (fila de ADMMPP.TBL_VIV_SEGUROS). Sin SQL ni HTTP.
Mapeo fisico -> atributo (lo aplica el repositorio, ver HomeLoanInsuranceRepository.COLUMNS):
  NUM_ID_SEGURO -> id | STR_DESCRIPCION -> descripcion | BLN_ESTADO -> estado (True = Activo) |
  STR_USUARIO_ACTUALIZACION -> usuario_actualizacion | DTM_FECHA_ACTUALIZACION -> fecha_actualizacion |
  STR_DESCRIPCION_LLAVE -> descripcion_llave (interno, no se publica en la API)
Los nombres logicos son los mismos en API (JSON), caso de uso, repositorio y dominio. En el JSON de la API el estado sigue
siendo el texto 'Activo'/'Inactivo' (contrato conservado); la traduccion bool <-> texto es del caso de uso y del presentador."""
from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class HomeLoanInsurance:
    descripcion: str
    estado: bool = True                           # BLN_ESTADO: True = Activo (no hay borrado fisico, S023-2)
    descripcion_llave: Optional[str] = None       # sin mayusculas ni espacios; la calcula el caso de uso
    id: Optional[int] = None                      # consecutivo automatico (no editable)
    usuario_actualizacion: Optional[str] = None
    fecha_actualizacion: Optional[datetime] = None
