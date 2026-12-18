"""Doble de pruebas de GenericSingleTableRepository: historial de cargues en memoria del sandbox local y de las pruebas.
Mismos metodos que la clase generica (get_last, save, get_page, get_all); no es una capa nueva. Datos FICTICIOS.
La entidad debe tener los atributos `id` (el de orden), `fecha_cargue` y los de insert_attrs."""
import threading
from dataclasses import replace
from datetime import datetime, timezone

from infrastructure.repositories.generic_single_table_repository import GenericSingleTableRepository


def _now():
    return datetime.now(timezone.utc).replace(microsecond=0, tzinfo=None)  # UTC sin zona, como DATETIME2


class InMemoryGenericSingleTableRepository(GenericSingleTableRepository):
    def __init__(self, clock=_now, **kwargs):
        super().__init__(**kwargs)
        self.clock = clock
        self._rows = []
        self._lock = threading.Lock()

    def reset(self):
        with self._lock:
            self._rows = []

    def save(self, entity):
        with self._lock:
            saved = replace(entity, id=len(self._rows) + 1, fecha_cargue=self.clock())
            self._rows.append(saved)
            return replace(saved)

    def get_page(self, filters, req):
        with self._lock:
            rows = list(self._rows)
        return self.page_in_memory(rows, filters, req)
