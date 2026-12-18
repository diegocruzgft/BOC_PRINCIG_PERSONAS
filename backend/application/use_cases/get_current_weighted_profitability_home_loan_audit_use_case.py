"""Caso de uso de consulta de la auditoria de cargues RP Actual Vivienda (get-audit). Solo lectura. Sin SQL."""
import dataclasses

import config
from application.use_cases.get_opex_home_loan_params_use_case import paged, parse_page
from application.use_cases.load_opex_home_loan_params_use_case import iso
from infrastructure.repositories.current_weighted_profitability_home_loan_repository import CurrentWeightedProfitabilityHomeLoanRepository


class GetCurrentWeightedProfitabilityHomeLoanAuditUseCase:
    def __init__(self, repository: CurrentWeightedProfitabilityHomeLoanRepository):
        self.repo = repository

    def execute(self, query):
        page = parse_page(query.get("page"))
        rows, total = self.repo.get_audit(page, config.PAGE_SIZE)
        items = [dict(dataclasses.asdict(a), fecha_hora=iso(a.fecha_hora)) for a in rows]
        return paged(items, total, page, config.PAGE_SIZE)
