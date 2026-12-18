"""Doble de pruebas de GenericCrudParametersRepository: tabla administrable en memoria del sandbox local y de las pruebas.
Mismos metodos de consulta que la clase generica (get_page, get_list); `add` es solo ayuda de pruebas (el alta real la hace el
SP_CRUD_* del banco, que no cambia). Datos FICTICIOS: `seed` = lista de entidades iniciales (sin orden, a proposito)."""
import threading
from dataclasses import replace

from domain.entities.page_request import PageRequest
from infrastructure.repositories.generic_crud_parameters_repository import GenericCrudParametersRepository


class InMemoryGenericCrudParametersRepository(GenericCrudParametersRepository):
    def __init__(self, seed=(), first_id=100, **kwargs):
        super().__init__(**kwargs)
        self._lock = threading.Lock()
        self._seed, self._first_id = list(seed), first_id
        self.reset()

    def reset(self):
        with self._lock:
            self._rows = [replace(e, id=self._first_id + i) for i, e in enumerate(self._seed)]

    def add(self, entity):
        with self._lock:
            ids = [r.id for r in self._rows] or [self._first_id - 1]
            self._rows.append(replace(entity, id=max(ids) + 1))

    def get_page(self, filters, req):
        with self._lock:
            rows = list(self._rows)
        return self.page_in_memory(rows, filters, req)

    def get_list(self):
        with self._lock:
            rows = list(self._rows)
        items, _ = self.page_in_memory(rows, {}, PageRequest(1, max(len(rows), 1), self.default_order[0], "asc"))
        return items
