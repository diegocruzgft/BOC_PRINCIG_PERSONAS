"""Caso de uso generico de consulta de la auditoria de un parametro administrable (get-audit). Solo lectura. Sin SQL."""
import config
from application.use_cases.get_entity_params_use_case import paged, parse_page
from utils.parameter_presenter import to_public


class GetEntityParamAuditUseCase:
    def __init__(self, repository, spec):
        self.repo, self.spec = repository, spec

    def execute(self, query):
        page = parse_page(query.get("page"))
        rows, total = self.repo.get_audit(page, config.PAGE_SIZE)
        return paged([to_public(a) for a in rows], total, page, config.PAGE_SIZE)
