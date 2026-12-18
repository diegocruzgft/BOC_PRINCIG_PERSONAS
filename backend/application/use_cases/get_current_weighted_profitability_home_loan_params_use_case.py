"""Caso de uso de consulta de la grilla RP Actual Vivienda (get-params). Solo lectura. Sin SQL."""
import dataclasses

import config
from application.use_cases.get_opex_home_loan_params_use_case import paged, parse_page
from application.use_cases.load_current_weighted_profitability_home_loan_params_use_case import fmt
from application.use_cases.load_opex_home_loan_params_use_case import iso, norm
from infrastructure.repositories.current_weighted_profitability_home_loan_repository import CurrentWeightedProfitabilityHomeLoanRepository


class GetCurrentWeightedProfitabilityHomeLoanParamsUseCase:
    def __init__(self, repository: CurrentWeightedProfitabilityHomeLoanRepository):
        self.repo = repository

    def execute(self, query):
        """query: page, segmento, linea, cluster, rango_cluster. Filtros: contiene, sin distinguir mayusculas (como el piloto)."""
        page = parse_page(query.get("page"))
        filters = {}
        for f in config.CWP_TEXT_FIELDS:
            v = query.get(f)
            filters[f] = norm(v) if v and norm(v) else None
        rows, total = self.repo.get_all(filters, page, config.PAGE_SIZE)
        items = [dict(dataclasses.asdict(r), fecha_cargue=iso(r.fecha_cargue), **{f: fmt(getattr(r, f)) for f in config.CWP_PCT_FIELDS})
                 for r in rows]
        out = paged(items, total, page, config.PAGE_SIZE)
        last = self.repo.get_last_load()  # CA1: usuario, fecha y hora (UTC)
        out["ultimo_cargue"] = {"usuario": last.usuario, "fecha_hora": iso(last.fecha_hora)} if last else None
        return out
