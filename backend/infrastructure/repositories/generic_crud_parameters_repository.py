"""GenericCrudParametersRepository: repositorio generico de tablas ADMINISTRABLES de parametros (p. ej. TO_115 Segmento especial;
en el banco el alta/edicion/baja las hace su SP_CRUD_*, que NO se modifica). Aqui solo la consulta: MPP_002 paginada, ordenada y
filtrada en la base (get_page) y la lista completa ordenada que alimenta los selects (get_list). Sin negocio: solo datos."""
from typing import List

from domain.entities.page_request import PageRequest
from infrastructure.repositories.parameters_repository import ParametersRepository


class GenericCrudParametersRepository(ParametersRepository):
    def get_list(self) -> List:
        """Todas las filas en el orden por defecto (sin paginar: listas de seleccion)."""
        cols = ", ".join(col for col, _ in self.columns)
        order = ", ".join("%s ASC" % self._physical(a) for a in self.default_order)
        rows = self._all("SELECT %s FROM %s ORDER BY %s" % (cols, self.source, order))
        return [self.entity(**{attr: r[i] for i, (_, attr) in enumerate(self.columns)}) for r in rows]
