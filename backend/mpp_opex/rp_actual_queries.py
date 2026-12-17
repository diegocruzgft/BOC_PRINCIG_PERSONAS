"""Consulta de la grilla RP Actual (get-params). Solo lectura. Auditoria: se reutiliza query_use_cases.GetAuditUseCase."""
from . import config
from . import rp_actual_config as cfg
from .domain import norm
from .query_use_cases import _paged, parse_page
from .rp_actual_domain import fmt


class RpActualGetParamsUseCase:
    def __init__(self, repository):
        self.repo = repository

    def execute(self, query):
        """query: page, segmento, linea, cluster, rango_cluster. Filtros: contiene, sin distinguir mayusculas (como el piloto)."""
        page = parse_page(query.get("page"))
        filters = {}
        for f in cfg.TEXT_FIELDS:
            v = query.get(f)
            filters[f] = norm(v) if v and norm(v) else None
        rows, total = self.repo.query(filters, page, config.PAGE_SIZE)
        items = [dict(r, **{f: fmt(r[f]) for f in cfg.PCT_FIELDS}) for r in rows]
        out = _paged(items, total, page, config.PAGE_SIZE)
        out["ultimo_cargue"] = self.repo.get_last_load()  # CA1
        return out
