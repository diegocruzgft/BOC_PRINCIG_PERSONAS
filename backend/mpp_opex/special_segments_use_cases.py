"""TO_115 Segmento especial (tabla administrable): grilla sin el Id, orden alfabetico ascendente por Descripcion y filtro por
Descripcion mientras se escribe. La grilla usa la paginacion del servidor de MPP_002. Codigo propio de la fabrica."""
from . import config
from .paging import InvalidRequest, build_page, check_text_filter, parse_page_request

SORTABLE = ("descripcion", "id")  # criterio 2: por defecto Descripcion ASC; el Id sigue pudiendo ordenar el backend aunque no se vea
DEFAULT_SORT = ("descripcion", "asc")


class GetSpecialSegmentsUseCase:
    def __init__(self, repository):
        self.repo = repository

    def execute(self, query):
        req = parse_page_request(query, SORTABLE, DEFAULT_SORT)
        text = (query.get("descripcion") or "").strip()
        check_text_filter("descripcion", text)
        items, total = self.repo.query(text or None, req)
        out = build_page(items, total, req)
        # El id se sigue devolviendo (lo necesitan la edicion y las listas); la grilla NO lo muestra (criterio 1).
        out["hidden_fields"] = config.HIDDEN_GRID_FIELDS[config.SPECIAL_SEGMENTS_PARAM_TYPE]
        return out


class GetSpecialSegmentsCatalogUseCase:
    """Listas (selects) que usan la tabla: completas y ordenadas por Descripcion ascendente (criterio 2). Sin paginacion."""

    def __init__(self, repository):
        self.repo = repository

    def execute(self, query):
        items = self.repo.list_all()
        return {"items": items, "total": len(items), "sort": "descripcion", "dir": "asc"}
