"""Doble de pruebas del CommercialPlantRepository: base simulada en memoria del sandbox local y de las pruebas. Misma interfaz que
commercial_plant_repository.py (no es una capa nueva). merge() ejecuta el doble del SP (in_memory_sp_merge_planta_comercial.py): mismos
pasos, mensajes y contrato que el SQL. La tabla se reemplaza de una vez y solo si el SP devuelve ok (atomico)."""
import threading
from dataclasses import replace
from datetime import datetime, timezone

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

    def merge(self, items_json, truncate):
        with self._lock:
            table = [{a: getattr(r, a) for a in _TABLE_ATTRS} for r in self._data]
            result, new = sp.run(items_json, truncate, table=table, now=self.clock())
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
