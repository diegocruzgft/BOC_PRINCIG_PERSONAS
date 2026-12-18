"""Doble de pruebas del CommercialPlantRepository: base simulada en memoria del sandbox local y de las pruebas. Misma interfaz que
commercial_plant_repository.py (no es una capa nueva). El reemplazo es atomico: se arma la lista nueva y se intercambia de una vez."""
import threading
from dataclasses import replace
from datetime import datetime, timezone

from domain.exceptions import RepositoryError
from infrastructure.repositories.commercial_plant_repository import CommercialPlantRepository


def _now():
    return datetime.now(timezone.utc).replace(microsecond=0, tzinfo=None)  # UTC sin zona, como DATETIME2


class InMemoryCommercialPlantRepository(CommercialPlantRepository):
    def __init__(self, clock=_now):
        self.clock = clock
        self._data = []
        self._lock = threading.Lock()
        self.fail_on_replace = False  # solo para pruebas: simula una caida a mitad del cargue

    def reset(self):
        with self._lock:
            self._data = []

    def replace_all(self, records, user):
        with self._lock:
            now = self.clock()
            new = [replace(r, fecha_cargue=now, usuario_cargue=user) for r in records]
            if self.fail_on_replace:
                raise RepositoryError("fallo simulado")  # antes de tocar _data: todo o nada
            replaced = len(self._data)
            self._data = new
            return replaced, now

    def get_all(self, page, page_size):
        with self._lock:
            rows = list(self._data)
        rows.sort(key=lambda r: (r.zona_comercial or "").casefold())  # sort() es estable: empates en orden de cargue
        start = (page - 1) * page_size
        return [replace(r) for r in rows[start:start + page_size]], len(rows)
