"""Casos de uso de consulta: grilla (get-params) y auditoria (get-audit). Solo lectura."""
from decimal import Decimal

from . import config
from .domain import format_value, norm, parse_bool, parse_int_col, parse_opex, parse_pct
from .specs import SPECS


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


def _paged(items, total, page, size):
    return {"items": items, "page": page, "page_size": size, "total": total,
            "total_pages": max(1, -(-total // size))}


class GetParamsUseCase:
    def __init__(self, repository, spec=None):
        self.repo = repository
        self.spec = spec or SPECS[config.PARAM_TYPE]

    def execute(self, query):
        """query: dict de str (page y un filtro por cada campo filtrable del spec).
        Filtros de texto: contiene, sin distinguir mayusculas. Numericos y Si/No: igualdad exacta. (NO_DEFINIDO D17)"""
        spec = self.spec
        page = parse_page(query.get("page"))
        filters = {}
        for f in spec.filter_fields:
            c, v = spec.col(f), query.get(f)
            if v is None or str(v).strip() == "":
                filters[f] = None
            elif c.kind == "catalog":
                filters[f] = norm(v)
            else:
                if c.kind == "int":
                    n, e = parse_int_col(str(v), c)
                elif c.kind == "bool":
                    n, e = parse_bool(str(v))
                else:  # pct / pct_points: igualdad; se acepta 0.125 o 12.5% en pct (sin rango: es un filtro)
                    n, e = (parse_pct(str(v), Decimal(-1), Decimal(1)) if c.kind == "pct" else parse_opex(str(v)))
                if e:
                    raise InvalidRequest("El filtro %s %s" % (f, e))
                filters[f] = n
        rows, total = self.repo.query(filters, page, config.PAGE_SIZE, param_type=spec.param_type)
        items = [dict(r, **{c.field: format_value(c, r[c.field]) if c.kind in ("pct", "pct_points", "bool") else r[c.field]
                            for c in spec.columns}) for r in rows]
        out = _paged(items, total, page, config.PAGE_SIZE)
        out["ultimo_cargue"] = self.repo.get_last_load(param_type=spec.param_type)  # CA1: usuario, fecha y hora (UTC)
        return out


class GetAuditUseCase:
    def __init__(self, repository, spec=None):
        self.repo = repository
        self.spec = spec or SPECS[config.PARAM_TYPE]

    def execute(self, query):
        page = parse_page(query.get("page"))
        rows, total = self.repo.get_audit(page, config.PAGE_SIZE, param_type=self.spec.param_type)
        return _paged(rows, total, page, config.PAGE_SIZE)
