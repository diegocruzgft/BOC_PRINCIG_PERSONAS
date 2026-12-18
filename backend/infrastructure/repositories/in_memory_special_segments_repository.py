"""Doble de pruebas del SpecialSegmentsRepository: base simulada en memoria del sandbox local y de las pruebas. Misma interfaz que
specialSegments_repository.py (no es una capa nueva). Catalogos FICTICIOS iguales a db/sql_ola4/10_apoyo_ola4.sql.
El reemplazo es atomico: se arma la lista nueva y se intercambia de una vez."""
import threading
from dataclasses import replace
from datetime import datetime, timezone

import config
from domain.entities.parameters_administration.special_segments import SpecialSegments, SpecialSegmentsCatalogs
from domain.exceptions import RepositoryError
from infrastructure.repositories.specialSegments_repository import SpecialSegmentsRepository

SEED_SEGMENTOS_ESPECIALES = ["SEG_ESPECIAL_FICTICIO_1", "SEG_ESPECIAL_FICTICIO_2"]
SEED_SEGMENTOS = ["SEG_FICTICIO_A", "SEG_FICTICIO_B", "SEG_FICTICIO_C"]
SEED_DESTINOS = ["DESTINO_FICTICIO_1", "DESTINO_FICTICIO_2", "DESTINO_FICTICIO_3"]


def _now():
    return datetime.now(timezone.utc).replace(microsecond=0, tzinfo=None)  # UTC sin zona, como DATETIME2


class InMemorySpecialSegmentsRepository(SpecialSegmentsRepository):
    def __init__(self, catalogs=None, clock=_now):
        self.catalogs = catalogs or SpecialSegmentsCatalogs(list(SEED_SEGMENTOS_ESPECIALES), list(SEED_SEGMENTOS), list(SEED_DESTINOS))
        self.clock = clock
        self._data = []
        self._lock = threading.Lock()
        self.fail_on_replace = False  # solo para pruebas: simula una caida a mitad del cargue

    def reset(self):
        with self._lock:
            self._data = []

    def get_catalogs(self):
        c = self.catalogs
        return SpecialSegmentsCatalogs(list(c.segmentos_especiales), list(c.segmentos), list(c.destinos))

    def replace_all(self, records, user):
        with self._lock:
            now = self.clock()
            new = [replace(r, fecha_cargue=now, usuario_cargue=user) for r in records]
            if self.fail_on_replace:
                raise RepositoryError("fallo simulado")  # antes de tocar _data: todo o nada
            replaced = len(self._data)
            self._data = new
            return replaced, now

    def get_all(self, filters, page, page_size):
        with self._lock:
            rows = list(self._data)
        for f in config.SPECIAL_SEGMENTS_SORT_FIELDS:
            if filters.get(f):
                rows = [r for r in rows if filters[f].casefold() in str(getattr(r, f)).casefold()]
        # sorted() es estable: con llaves iguales se conserva el orden de cargue
        rows = sorted(rows, key=lambda r: tuple(str(getattr(r, f)).casefold() for f in config.SPECIAL_SEGMENTS_SORT_FIELDS))
        start = (page - 1) * page_size
        return [replace(r) for r in rows[start:start + page_size]], len(rows)
