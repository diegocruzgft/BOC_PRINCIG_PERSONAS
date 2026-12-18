"""Entidad de dominio de TO_116 Planta comercial (fila de ADMMPP.TBL_PLANTA_COMERCIAL). Sin SQL ni HTTP.
Mapeo fisico -> atributo (lo aplica el repositorio):
  STR_CODIGO -> codigo | STR_USUARIO_COMERCIAL_ORIGINDR -> usuario_comercial_originador | STR_ZONA_COMERCIAL -> zona_comercial
  DTM_FECHA_CARGUE -> fecha_cargue | STR_USUARIO_CARGUE -> usuario_cargue
(En el real: reutilizar/extender domain/entities/parameters_administration/commercial_plant.py.)"""
from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class CommercialPlant:
    codigo: str
    usuario_comercial_originador: Optional[str] = None
    zona_comercial: Optional[str] = None
    fecha_cargue: Optional[datetime] = None   # lo asigna el repositorio al cargar
    usuario_cargue: Optional[str] = None      # lo asigna el repositorio al cargar
