"""Entidad de dominio de la tabla administrable Segmento especial (TO_115; fila de ADMMPP.TBL_SEGMENTOS_ESPECIALES). Sin SQL ni HTTP.
En el banco ya existen SP_CRUD_SEGMENTOS_ESPECIALES y VW_ITEMS_SEGMENTOS_ESPECIALES, pero su DDL no esta en Kora: esta estructura
es PROPUESTA para el sandbox. Mapeo fisico -> atributo (lo aplica el repositorio, ver config.SPECIAL_SEGMENTS_COLUMNS):
  NUM_ID_SEGMENTO_ESPECIAL -> id | STR_DESCRIPCION -> descripcion"""
from dataclasses import dataclass
from typing import Optional


@dataclass
class SpecialSegment:
    descripcion: str
    id: Optional[int] = None   # lo asigna la base (IDENTITY); la edicion y las listas lo usan aunque la grilla no lo muestre
