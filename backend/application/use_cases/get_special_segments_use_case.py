"""Caso de uso de consulta de la grilla de Tasas segmentos especiales (get-params, HU TO_114). Solo lectura (criterio 3). Sin SQL."""
import dataclasses
from decimal import Decimal

import config
from infrastructure.repositories.file_load_control_repository import FileLoadControlRepository
from infrastructure.repositories.specialSegments_repository import SpecialSegmentsRepository
from utils.parameters_helpers import iso, norm, paged, parse_page


def _jsonable(v):
    return format(v.normalize(), "f") if isinstance(v, Decimal) else v


class GetSpecialSegmentsUseCase:
    def __init__(self, repository: SpecialSegmentsRepository, file_load_control: FileLoadControlRepository):
        self.repo = repository
        self.control = file_load_control

    def execute(self, query):
        """query: dict de str (page y los 5 campos de filtro). Filtros de texto: 'contiene', sin distinguir mayusculas (criterio 4)."""
        page = parse_page(query.get("page"))
        filters = {f: (norm(query[f]) if query.get(f) and norm(query[f]) else None) for f in config.SPECIAL_SEGMENTS_SORT_FIELDS}
        rows, total = self.repo.get_all(filters, page, config.PAGE_SIZE)
        items = [{k: _jsonable(v) for k, v in dict(dataclasses.asdict(r), fecha_cargue=iso(r.fecha_cargue)).items()} for r in rows]
        last = self.control.get_last_load(config.SPECIAL_SEGMENTS)
        out = paged(items, total, page, config.PAGE_SIZE)
        return dict(nombre=config.SPECIAL_SEGMENTS_NAME, **out,
                    ultimo_cargue={"usuario": last.usuario, "fecha_hora": iso(last.fecha_hora)} if last else None)
