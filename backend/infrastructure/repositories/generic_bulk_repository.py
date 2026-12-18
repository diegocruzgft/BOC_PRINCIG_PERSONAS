"""GenericBulkRepository: repositorio generico de parametros de cargue masivo (tabla reemplazada en bloque por un SP_MERGE_*).
MPP_002: la consulta de la grilla (get_all) esta paginada, ordenada y filtrada en la base (ParametersRepository.get_page).
El reemplazo (replace_all) lo define cada parametro (p. ej. OpexHomeLoanRepository). Sin negocio: solo datos."""
from typing import Tuple

from domain.entities.page_request import PageRequest
from infrastructure.repositories.parameters_repository import ParametersRepository


class GenericBulkRepository(ParametersRepository):
    def get_all(self, filters: dict, req: PageRequest) -> Tuple[list, int]:
        """Grilla del parametro: -> (entidades de la pagina, total con el filtro aplicado)."""
        return self.get_page(filters, req)
