"""Caso de uso generico de consulta de la grilla de un parametro administrable (get-table). Solo lectura. Sin SQL.
10 registros por pagina (config.PAGE_SIZE), orden por ID ascendente (lo aplica el Repository), filtro de Descripcion
«contiene» y, si la tabla tiene Estado, filtro por Estado."""
import config
from application.use_cases.save_entity_param_use_case import parse_estado
from domain.exceptions import BusinessRuleError
from utils.parameter_presenter import to_public


def parse_page(value):
    try:
        page = int(value or 1)
    except (TypeError, ValueError):
        raise BusinessRuleError("PAGINA_INVALIDA", "El parametro page debe ser un entero mayor o igual a 1")
    if page < 1:
        raise BusinessRuleError("PAGINA_INVALIDA", "El parametro page debe ser un entero mayor o igual a 1")
    return page


def paged(items, total, page, size):
    return {"items": items, "page": page, "page_size": size, "total": total, "total_pages": max(1, -(-total // size))}


class GetEntityParamsUseCase:
    def __init__(self, repository, spec):
        self.repo, self.spec = repository, spec

    def execute(self, query):
        page = parse_page(query.get("page"))
        descripcion = (query.get("descripcion") or "").strip() or None
        estado = parse_estado(query["estado"]) if self.spec.has_estado and (query.get("estado") or "").strip() else None
        rows, total = self.repo.get_all(descripcion, estado, config.FLAGS["SEARCH_CASE_SENSITIVE"], page, config.PAGE_SIZE)
        return paged([to_public(r) for r in rows], total, page, config.PAGE_SIZE)
