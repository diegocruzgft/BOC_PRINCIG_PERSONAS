"""Entidad de auditoria de las tablas administrables (fila de ADMMPP.TBL_AUDITORIA_ADMIN_TABLAS, estructura PROPUESTA hasta
conocer el DDL real de TBL_CONFIG_AUDITORIA_PARAMETROS). Sin SQL ni HTTP.
Mapeo: NUM_ID_AUDITORIA -> id | DTM_FECHA_HORA -> fecha_hora | STR_USUARIO -> usuario | STR_OPERACION -> operacion |
NUM_ID_REGISTRO -> id_registro | LOB_VALOR_ANTERIOR -> valor_anterior | LOB_VALOR_NUEVO -> valor_nuevo.
(STR_PARAMETRO, la llave de la tabla auditada, solo se usa para filtrar y no es atributo.)"""
from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class ParameterAudit:
    fecha_hora: datetime
    usuario: str
    operacion: str                              # CREAR | EDITAR | ELIMINAR
    id_registro: int
    valor_anterior: Optional[str] = None        # JSON del registro antes (EDITAR, ELIMINAR)
    valor_nuevo: Optional[str] = None           # JSON del registro despues (CREAR, EDITAR)
    id: Optional[int] = None
