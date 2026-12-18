"""Entidad de dominio del parametro Estamentos de TO_100 (fila de ADMMPP.TBL_ESTAMENTOS). Sin SQL ni HTTP.
Mapeo fisico -> atributo (lo aplica el repositorio, ver EstamentoRepository.COLUMNS):
  NUM_ID_ESTAMENTO -> id | STR_DESCRIPCION -> descripcion | STR_USUARIO_ACTUALIZACION -> usuario_actualizacion
  DTM_FECHA_ACTUALIZACION -> fecha_actualizacion | STR_DESCRIPCION_LLAVE -> descripcion_llave (interno, no se publica en la API)
Los nombres logicos son los mismos en API (JSON), caso de uso, repositorio y dominio.
Nombre de clase: no hay equivalente en ingles fiel de «estamento» y la entidad real (si existe) no esta en este repo; el
nombre queda pendiente de confirmar contra el codigo del banco (docs/CAMBIOS_POR_CAPA.md). Estamento se relaciona con las
aprobaciones reales establishment_approval.py y special_establishment_approval.py, que NO se duplican aqui."""
from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class Estamento:
    descripcion: str
    descripcion_llave: Optional[str] = None       # sin mayusculas ni espacios; la calcula el caso de uso
    id: Optional[int] = None                      # consecutivo automatico (no editable)
    usuario_actualizacion: Optional[str] = None
    fecha_actualizacion: Optional[datetime] = None
