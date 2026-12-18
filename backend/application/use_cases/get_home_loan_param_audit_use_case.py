"""Caso de uso de consulta de la auditoria de cargues (get-audit) de un parametro de Vivienda. Solo lectura. Sin SQL.
Es el mismo para todos los parametros: recibe el repositorio del parametro y la entidad de auditoria es comun."""
import dataclasses

import config
from application.use_cases.get_home_loan_params_use_case import paged, parse_page
from application.use_cases.load_home_loan_params_use_case import iso


class GetHomeLoanParamAuditUseCase:
    def __init__(self, repository):
        self.repo = repository

    def execute(self, query):
        page = parse_page(query.get("page"))
        rows, total = self.repo.get_audit(page, config.PAGE_SIZE)
        items = [dict(dataclasses.asdict(a), fecha_hora=iso(a.fecha_hora)) for a in rows]
        return paged(items, total, page, config.PAGE_SIZE)
