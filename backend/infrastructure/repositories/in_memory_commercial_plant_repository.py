"""Doble de pruebas del CommercialPlantRepository: base simulada en memoria del sandbox local y de las pruebas. Misma interfaz que
commercial_plant_repository.py (no es una capa nueva). bulk_upsert() ejecuta el doble del SP (in_memory_sp_merge_planta_comercial.py): mismos
pasos, mensajes y contrato que el SQL. La tabla se reemplaza de una vez y solo si el SP devuelve ok (atomico)."""
import json
import threading
from dataclasses import replace
from datetime import datetime, timezone

import config
from domain.entities.parameters_administration.commercial_plant import CommercialPlant
from domain.exceptions import RepositoryError
from infrastructure.repositories import in_memory_sp_merge_planta_comercial as sp
from infrastructure.repositories.commercial_plant_repository import CommercialPlantRepository

_TABLE_ATTRS = ("codigo", "usuario_comercial_originador", "zona_comercial", "fecha_cargue", "usuario_cargue")


def _now():
    return datetime.now(timezone.utc).replace(microsecond=0, tzinfo=None)  # UTC sin zona, como DATETIME2


class InMemoryCommercialPlantRepository(CommercialPlantRepository):
    def __init__(self, clock=_now):
        self.clock = clock  # SYSDATETIME() del SP cuando el JSON no trae ProcessedDate
        self._data = []
        self._lock = threading.Lock()
        self.fail_on_replace = False  # solo para pruebas: simula una caida a mitad del cargue

    def reset(self):
        with self._lock:
            self._data = []

    def get_columns_excel(self, str_id):
        """Doble de ADMMPP.TBL_CONF_GRID: las columnas de la HU (config.CONFIG_JSON_COMMERCIAL_PLANT), igual que el script
        db/sql_ola4/14_conf_grid_ola4.sql. Falla con ValueError si el STR_ID no es el de la HU, como el repositorio SQL."""
        if str_id.strip().upper() != config.GRID_ID_COMMERCIAL_PLANT.upper():
            raise ValueError(f"No existe configuración de columnas Excel para '{str_id.strip().upper()}'.")
        return list(config.CONFIG_JSON_COMMERCIAL_PLANT["VALID_COLUMNS"])

    def bulk_upsert(self, items, batch_size=500):
        with self._lock:
            table = [{a: getattr(r, a) for a in _TABLE_ATTRS} for r in self._data]
            result, new = sp.run(json.dumps(items, ensure_ascii=False), True, table=table, now=self.clock())
            result.registros_anteriores = len(self._data)
            if not result.ok:
                return result
            if self.fail_on_replace:
                raise RepositoryError("fallo simulado")  # antes de tocar _data: todo o nada
            self._data = [CommercialPlant(**row) for row in new]
            return result

    def get_all(self, page, page_size):
        with self._lock:
            rows = list(self._data)
        rows.sort(key=lambda r: (r.zona_comercial or "").casefold())  # sort() es estable: empates en orden de cargue
        start = (page - 1) * page_size
        return [replace(r) for r in rows[start:start + page_size]], len(rows)
