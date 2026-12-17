"""Consulta de la grilla de solo lectura (get-params), generica por tipo de parametro."""
from . import config
from .common import norm


class InvalidRequest(Exception):
    pass


def parse_page(value):
    try:
        page = int(value or 1)
    except (TypeError, ValueError):
        raise InvalidRequest("El parametro page debe ser un entero mayor o igual a 1")
    if page < 1:
        raise InvalidRequest("El parametro page debe ser un entero mayor o igual a 1")
    return page


def jsonable(v):
    from decimal import Decimal
    return format(v.normalize(), "f") if isinstance(v, Decimal) else v


class GetParamsUseCase:
    param_type = None

    def __init__(self, repository):
        self.repo = repository

    def execute(self, query):
        """Filtros de texto: 'contiene', sin distinguir mayusculas, sobre los campos de filter_fields."""
        cfg = config.PARAMS[self.param_type]
        page = parse_page(query.get("page"))
        filters = {f: (norm(query[f]) if query.get(f) and norm(query[f]) else None) for f in cfg["filter_fields"]}
        rows, total = self.repo.query(self.param_type, filters, page, config.PAGE_SIZE)
        items = [{k: jsonable(v) for k, v in r.items()} for r in rows]
        return {"nombre": cfg["name"], "items": items, "page": page, "page_size": config.PAGE_SIZE, "total": total,
                "total_pages": max(1, -(-total // config.PAGE_SIZE)), "ultimo_cargue": self.repo.get_last_load(self.param_type)}


class GetSpecialSegmentsUseCase(GetParamsUseCase):
    param_type = "special_segments"


class GetCommercialPlantUseCase(GetParamsUseCase):
    param_type = "commercial_plant"
