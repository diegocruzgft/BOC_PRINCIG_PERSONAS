"""VivOpexGridRepository: lecturas de la grilla de OPEX Vivienda (get-params, HU VIV_018 CA1, CA3, CA4) sobre SQL Server (pyodbc).
Hereda de VivOpexRepository (plantilla de cargue: bulk_upsert -> SP_MERGE_VIV_TASAS_OPEX con @items_json y @truncate, y
get_columns_excel -> ADMMPP.TBL_CONF_GRID) y solo agrega get_all y get_last_load. SOLO accede a datos: no valida negocio y no
conoce HTTP ni casos de uso. Devuelve dicts con los nombres logicos (el contrato de la API). ESCRITO Y NO EJECUTADO: no hay SQL Server
ni pyodbc en el entorno de construccion. Conexion solo por variables de entorno; consultas parametrizadas; mapeo EXPLICITO
columna fisica -> campo (_COLUMNS). No hay auditoria: la HU no la exige (el ultimo cargue sale de la propia tabla).
El doble de pruebas en memoria (in_memory_viv_opex_repository.py) implementa esta misma interfaz."""
from typing import Dict, List, Optional, Tuple

import config
from infrastructure.repositories.sql_server_db import SqlServerDb
from infrastructure.repositories.viv_opex_repository import VivOpexRepository

# Mapeo explicito (columna fisica de la vista -> campo), en el orden del SELECT
_COLUMNS = (("STR_SEGMENTO", "segmento"), ("STR_LINEA", "linea"),
            ("NUM_RANGO_PLAZO_INFERIOR", "rango_plazo_inferior"), ("NUM_RANGO_MONTO_INFERIOR", "rango_monto_inferior"),
            ("NUM_OPEX_EA", "opex_ea"), ("DTM_FECHA_CREACION", "fecha_cargue"), ("STR_USUARIO_CREACION", "usuario_cargue"))
_PHYSICAL = dict((attr, col) for col, attr in _COLUMNS)
ORDER = "ORDER BY STR_SEGMENTO ASC, STR_LINEA ASC, NUM_RANGO_PLAZO_INFERIOR ASC, NUM_RANGO_MONTO_INFERIOR ASC"


def _like(text):
    return "%" + text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_").replace("[", "\\[") + "%"


class VivOpexGridRepository(VivOpexRepository):
    def __init__(self, connect=None):
        super().__init__(SqlServerDb(connect))

    def _all(self, sql, params=()):
        return self.db.fetch_all(sql, params)

    def get_all(self, filters: dict, page: int, page_size: int) -> Tuple[List[Dict], int]:
        """filters: dict de los 4 campos de la llave (None = sin filtro). Orden ascendente de la HU (se aplica aqui:
        la vista no lo garantiza). Paginado. -> (filas como dict, total)."""
        view = config.VIEWS_BY_PARAM_TYPE[config.PARAM_TYPE]
        where, params = [], []
        for f in ("segmento", "linea"):
            if filters.get(f):
                where.append("%s LIKE ? ESCAPE '\\'" % _PHYSICAL[f])
                params.append(_like(filters[f]))
        for f in ("rango_plazo_inferior", "rango_monto_inferior"):
            if filters.get(f) is not None:
                where.append("%s = ?" % _PHYSICAL[f])
                params.append(filters[f])
        w = (" WHERE " + " AND ".join(where)) if where else ""
        total = self._all("SELECT COUNT(*) FROM %s%s" % (view, w), params)[0][0]
        cols = ", ".join(col for col, _ in _COLUMNS)
        rows = self._all("SELECT %s FROM %s%s %s OFFSET ? ROWS FETCH NEXT ? ROWS ONLY" % (cols, view, w, ORDER),
                         params + [(page - 1) * page_size, page_size])
        return [{attr: r[i] for i, (_, attr) in enumerate(_COLUMNS)} for r in rows], total

    def get_last_load(self) -> Optional[Dict]:
        """CA1: usuario y fecha (UTC) del ultimo cargue = los de la tabla (un cargue exitoso reemplaza todo con la misma fecha)."""
        view = config.VIEWS_BY_PARAM_TYPE[config.PARAM_TYPE]
        rows = self._all("SELECT TOP (1) STR_USUARIO_CREACION, DTM_FECHA_CREACION FROM %s ORDER BY DTM_FECHA_CREACION DESC" % view)
        return {"usuario": rows[0][0], "fecha_hora": rows[0][1]} if rows else None
