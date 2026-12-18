"""Caso de uso de consulta de la auditoria de cargues OPEX Vivienda (get-audit). Solo lectura. Sin SQL."""
import dataclasses

from application.use_cases.get_opex_home_loan_params_use_case import paged, parse_page_request
from application.use_cases.load_opex_home_loan_params_use_case import iso
from infrastructure.repositories.opex_home_loan_repository import OpexHomeLoanRepository


class GetOpexHomeLoanAuditUseCase:
    def __init__(self, repository: OpexHomeLoanRepository):
        self.repo = repository

    def execute(self, query):
        req = parse_page_request(query, ("id",), ("id", "desc"))  # auditoria: mas reciente primero; acepta size (MPP_002)
        rows, total = self.repo.get_audit(req.page, req.size)
        items = [dict(dataclasses.asdict(a), fecha_hora=iso(a.fecha_hora)) for a in rows]
        out = paged(items, total, req.page, req.size)
        out["sort"], out["dir"] = req.sort, req.direction
        return out
