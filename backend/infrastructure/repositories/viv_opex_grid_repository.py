"""VivOpexGridRepository: lecturas de la grilla de OPEX Vivienda (get-params, HU VIV_018 CA1, CA3, CA4 y MPP_002) sobre SQL Server (pyodbc).
Hereda de VivOpexRepository (plantilla de cargue: bulk_upsert -> SP_MERGE_VIV_TASAS_OPEX con @items_json y @truncate, y
get_columns_excel -> ADMMPP.TBL_CONF_GRID) y de ParametersRepository (MPP_002: get_page, filtro/orden/pagina en la base) y solo agrega get_all
y get_last_load. SOLO accede a datos: no valida negocio y no conoce HTTP ni casos de uso. Devuelve VivOpexRow (modelo de lectura de la grilla).
ESCRITO Y NO EJECUTADO: no hay SQL Server ni pyodbc en el entorno de construccion. Conexion solo por variables de entorno; consultas
parametrizadas; mapeo EXPLICITO columna fisica -> campo (_COLUMNS). No hay auditoria: la HU no la exige (el ultimo cargue sale de la propia tabla).
El doble de pruebas en memoria (in_memory_viv_opex_repository.py) implementa esta misma interfaz."""
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Dict, Optional, Tuple

import config
from domain.entities.page_request import PageRequest
from infrastructure.repositories.parameters_repository import ParametersRepository
from infrastructure.repositories.sql_server_db import SqlServerDb
from infrastructure.repositories.viv_opex_repository import VivOpexRepository


@dataclass
class VivOpexRow:
    """Fila de la grilla (VW_VIV_TASAS_OPEX), con los nombres logicos del contrato de la API. Solo lectura."""
    segmento: str
    linea: str
    rango_plazo_inferior: int
    rango_monto_inferior: int
    opex_ea: Decimal
    fecha_cargue: Optional[datetime] = None
    usuario_cargue: Optional[str] = None


# Mapeo explicito (columna fisica de la vista -> campo), en el orden del SELECT
_COLUMNS = (("STR_SEGMENTO", "segmento"), ("STR_LINEA", "linea"),
            ("NUM_RANGO_PLAZO_INFERIOR", "rango_plazo_inferior"), ("NUM_RANGO_MONTO_INFERIOR", "rango_monto_inferior"),
            ("NUM_OPEX_EA", "opex_ea"), ("DTM_FECHA_CREACION", "fecha_cargue"), ("STR_USUARIO_CREACION", "usuario_cargue"))
DEFAULT_ORDER = ("segmento", "linea", "rango_plazo_inferior", "rango_monto_inferior")  # orden de la HU VIV_018


class VivOpexGridRepository(VivOpexRepository, ParametersRepository):
    def __init__(self, connect=None):
        ParametersRepository.__init__(self, source=config.VIEWS_BY_PARAM_TYPE[config.PARAM_TYPE], entity=VivOpexRow, columns=_COLUMNS,
                                      default_order=DEFAULT_ORDER, connect=connect)
        self.db = SqlServerDb(connect)

    def get_all(self, filters: dict, req: PageRequest) -> Tuple[list, int]:
        """MPP_002: filtro, orden y pagina se resuelven en la base (get_page). -> (VivOpexRow de la pagina, total con el filtro)."""
        return self.get_page(filters, req)

    def get_last_load(self) -> Optional[Dict]:
        """CA1: usuario y fecha (UTC) del ultimo cargue = los de la tabla (un cargue exitoso reemplaza todo con la misma fecha)."""
        rows = self._all("SELECT TOP (1) STR_USUARIO_CREACION, DTM_FECHA_CREACION FROM %s ORDER BY DTM_FECHA_CREACION DESC" % self.source)
        return {"usuario": rows[0][0], "fecha_hora": rows[0][1]} if rows else None
