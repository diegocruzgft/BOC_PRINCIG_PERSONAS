"""Entidad de dominio del control de cargues de archivo (una fila por cargue, exitoso o rechazado). Sin SQL ni HTTP.
Mapeo fisico (ADMMPP.TBL_CONTROL_CARGUES) -> atributo: STR_PARAM_TYPE -> param_type | DTM_FECHA_HORA -> fecha_hora |
STR_USUARIO -> usuario | STR_RESULTADO -> resultado | STR_NOMBRE_ARCHIVO -> nombre_archivo |
NUM_REGISTROS_NUEVOS -> registros_nuevos | NUM_REGISTROS_ANTERIORES -> registros_anteriores | STR_DETALLE -> detalle.
(En el real: el control de cargues y la auditoria existentes, FileLoadControlRepository / TBL_CONFIG_AUDITORIA_PARAMETROS.)"""
from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class FileLoadControl:
    param_type: str
    usuario: str
    resultado: str                              # EXITOSO | RECHAZADO
    nombre_archivo: Optional[str] = None
    registros_nuevos: Optional[int] = None
    registros_anteriores: Optional[int] = None
    detalle: Optional[str] = None
    fecha_hora: Optional[datetime] = None       # UTC; lo asigna el repositorio si no viene
