"""Casos de uso de consulta: grilla (get-params) y auditoria (get-audit). Solo lectura."""
from . import config
from .domain import format_opex, parse_int, norm, INT32_MAX, INT64_MAX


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
    def __init__(self, repository):
        self.repo = repository

    def execute(self, query):
        """query: dict de str (page, segmento, linea, rango_plazo_inferior, rango_monto_inferior).
        Filtros de texto: contiene, sin distinguir mayusculas. Numericos: igualdad exacta. (NO_DEFINIDO D17)"""
        page = parse_page(query.get("page"))
        filters = {}
        for f in ("segmento", "linea"):
            v = query.get(f)
            filters[f] = norm(v) if v and norm(v) else None
        for f, upper in (("rango_plazo_inferior", INT32_MAX), ("rango_monto_inferior", INT64_MAX)):
            v = query.get(f)
            if v is None or str(v).strip() == "":
                filters[f] = None
                continue
            n, e = parse_int(str(v), upper)
            if e:
                raise InvalidRequest("El filtro %s %s" % (f, e))
            filters[f] = n
        rows, total = self.repo.query(filters, page, config.PAGE_SIZE)
        items = [dict(r, opex_ea=format_opex(r["opex_ea"])) for r in rows]
        out = _paged(items, total, page, config.PAGE_SIZE)
        out["ultimo_cargue"] = self.repo.get_last_load()  # CA1: usuario, fecha y hora (UTC)
        return out


class GetAuditUseCase:
    def __init__(self, repository):
        self.repo = repository

    def execute(self, query):
        page = parse_page(query.get("page"))
        rows, total = self.repo.get_audit(page, config.PAGE_SIZE)
        return _paged(rows, total, page, config.PAGE_SIZE)
