"""Entidades de dominio de TO_114 Tasas segmentos especiales (fila de ADMMPP.TBL_TASAS_SEG_ESPECIALES). Sin SQL ni HTTP.
Mapeo fisico -> atributo (lo aplica el repositorio):
  STR_SEGMENTO_ESPECIAL -> segmento_especial | STR_SEGMENTO -> segmento | STR_DESTINO -> destino
  STR_SEGURO_CUOTA_PROTEGIDA -> seguro_cuota_protegida | STR_SEGURO_VIVE_LA_VIDA -> seguro_vive_la_vida
  NUM_TASA_ESPECIAL_MV -> tasa_especial_mv | STR_FECHA_VIGENCIA -> fecha_vigencia | STR_ESTADO -> estado
  DTM_FECHA_CARGUE -> fecha_cargue | STR_USUARIO_CARGUE -> usuario_cargue
Los nombres logicos son los mismos en API, caso de uso, repositorio y dominio (el contrato de la API no cambia).
(En el real: reutilizar/extender domain/entities/parameters_administration/special_segments.py.)"""
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from typing import List, Optional


@dataclass
class SpecialSegments:
    segmento_especial: str
    segmento: str
    destino: str
    seguro_cuota_protegida: str
    seguro_vive_la_vida: str
    tasa_especial_mv: Decimal
    fecha_vigencia: str     # Q-114-3: se guarda como texto (VARCHAR)
    estado: str
    fecha_cargue: Optional[datetime] = None   # lo asigna el repositorio al cargar
    usuario_cargue: Optional[str] = None      # lo asigna el repositorio al cargar


@dataclass
class SpecialSegmentsCatalogs:
    """Valores vigentes de los catalogos contra los que valida el SP (S114-3, pasos 6 a 8). Solo los usa el doble en memoria como sus tablas
    de catalogo; el repositorio SQL no los lee (los lee el SP)."""
    segmentos_especiales: List[str] = field(default_factory=list)
    segmentos: List[str] = field(default_factory=list)
    destinos: List[str] = field(default_factory=list)
