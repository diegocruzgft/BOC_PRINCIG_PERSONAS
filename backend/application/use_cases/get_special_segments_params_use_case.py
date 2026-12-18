"""TO_115 Segmento especial (tabla administrable): grilla sin el Id, orden alfabetico ascendente por Descripcion y filtro por
Descripcion mientras se escribe. Usa la paginacion del servidor de MPP_002 (parse_page_request / paged del caso de uso de consulta
existente) y el GenericCrudParametersRepository configurado: solo configuracion, sin repositorio ni entidad de consulta nuevos. Sin SQL."""
import dataclasses

import config
from application.use_cases.get_opex_home_loan_params_use_case import check_text_filter, paged, parse_page_request
from infrastructure.repositories.generic_crud_parameters_repository import GenericCrudParametersRepository

SORTABLE = ("descripcion", "id")  # criterio 2: por defecto Descripcion ASC; el Id sigue pudiendo ordenar el backend aunque no se vea
DEFAULT_SORT = ("descripcion", "asc")


class GetSpecialSegmentsParamsUseCase:
    def __init__(self, repository: GenericCrudParametersRepository):
        self.repo = repository

    def execute(self, query):
        req = parse_page_request(query, SORTABLE, DEFAULT_SORT)
        text = (query.get("descripcion") or "").strip()
        check_text_filter("descripcion", text)
        rows, total = self.repo.get_page({"descripcion": text or None}, req)
        out = paged([dataclasses.asdict(r) for r in rows], total, req.page, req.size)
        out["sort"], out["dir"] = req.sort, req.direction
        # El id se sigue devolviendo (lo necesitan la edicion y las listas); la grilla NO lo muestra (criterio 1).
        out["hidden_fields"] = config.HIDDEN_GRID_FIELDS[config.SPECIAL_SEGMENTS_PARAM_TYPE]
        return out


class GetSpecialSegmentsCatalogUseCase:
    """Listas (selects) que usan la tabla: completas y ordenadas por Descripcion ascendente (criterio 2). Sin paginacion."""

    def __init__(self, repository: GenericCrudParametersRepository):
        self.repo = repository

    def execute(self, query):
        items = [dataclasses.asdict(r) for r in self.repo.get_list()]
        return {"items": items, "total": len(items), "sort": "descripcion", "dir": "asc"}
