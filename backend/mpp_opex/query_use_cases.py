"""Casos de uso de consulta: grilla (get-params) y auditoria (get-audit). Solo lectura."""
from . import config
from .paging import InvalidRequest, PageRequest, build_page, check_text_filter, parse_page_request
from .domain import format_opex, parse_int, norm, INT32_MAX, INT64_MAX


SORTABLE = ("segmento", "linea", "rango_plazo_inferior", "rango_monto_inferior", "opex_ea")  # MPP_002: lista blanca
DEFAULT_SORT = ("segmento", "asc")  # CA4 de VIV_018: orden de la HU


class GetParamsUseCase:
    def __init__(self, repository):
        self.repo = repository

    def execute(self, query):
        """query: dict de str (page, segmento, linea, rango_plazo_inferior, rango_monto_inferior).
        Filtros de texto: contiene, sin distinguir mayusculas. Numericos: igualdad exacta. (NO_DEFINIDO D17)"""
        req = parse_page_request(query, SORTABLE, DEFAULT_SORT)  # MPP_002: page, size, sort, dir
        filters = {}
        for f in ("segmento", "linea"):
            v = query.get(f)
            check_text_filter(f, v and norm(v))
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
        rows, total = self.repo.query(filters, req)  # MPP_002: filtro, orden y pagina los resuelve la base
        items = [dict(r, opex_ea=format_opex(r["opex_ea"])) for r in rows]
        out = build_page(items, total, req)
        out["ultimo_cargue"] = self.repo.get_last_load()  # CA1: usuario, fecha y hora (UTC)
        return out


class GetAuditUseCase:
    def __init__(self, repository):
        self.repo = repository

    def execute(self, query):
        req = parse_page_request(query, ("id",), ("id", "desc"))  # auditoria: mas reciente primero
        rows, total = self.repo.get_audit(req.page, req.size)
        return build_page(rows, total, req)
