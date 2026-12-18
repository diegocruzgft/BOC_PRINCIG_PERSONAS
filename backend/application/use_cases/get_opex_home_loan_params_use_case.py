"""Caso de uso de consulta de la grilla OPEX Vivienda (get-params). Solo lectura. Sin SQL."""
import dataclasses

import config
from application.use_cases.load_opex_home_loan_params_use_case import INT32_MAX, INT64_MAX, format_opex, iso, norm, parse_int
from domain.entities.page_request import PageRequest
from domain.exceptions import InvalidRequest
from infrastructure.repositories.opex_home_loan_repository import OpexHomeLoanRepository


def _int(value, name):
    try:
        n = int(value)
    except (TypeError, ValueError):
        raise InvalidRequest("El parametro %s debe ser un entero mayor o igual a 1" % name)
    if n < 1:
        raise InvalidRequest("El parametro %s debe ser un entero mayor o igual a 1" % name)
    return n


def parse_page(value):
    return _int(value or 1, "page")


def parse_page_request(query, sortable, default_sort):
    """MPP_002: query (dict de str) -> PageRequest (page >= 1, size 10|30|50, sort de la lista blanca `sortable`, dir asc|desc).
    default_sort: (campo, direccion) cuando no llega sort. Lo reutilizan los demas casos de uso de consulta de grillas."""
    page = parse_page(query.get("page"))
    size = _int(query.get("size") or config.DEFAULT_PAGE_SIZE, "size")
    if size not in config.PAGE_SIZES:
        raise InvalidRequest("El parametro size debe ser uno de: %s" % ", ".join(str(x) for x in config.PAGE_SIZES))
    sort = query.get("sort") or default_sort[0]
    if sort not in sortable:
        raise InvalidRequest("El parametro sort debe ser uno de: %s" % ", ".join(sortable))
    direction = (query.get("dir") or (default_sort[1] if sort == default_sort[0] else "asc")).lower()
    if direction not in ("asc", "desc"):
        raise InvalidRequest("El parametro dir debe ser asc o desc")
    return PageRequest(page, size, sort, direction)


def check_text_filter(name, value):
    """S002-2: minimo de caracteres del filtro de texto, solo si el interruptor del servidor esta encendido."""
    if value and config.enforce_min_chars_server() and len(value) < config.FILTER_MIN_CHARS:
        raise InvalidRequest("El filtro %s requiere al menos %d caracteres" % (name, config.FILTER_MIN_CHARS))


def paged(items, total, page, size):
    return {"items": items, "page": page, "page_size": size, "page_sizes": list(config.PAGE_SIZES), "total": total,
            "total_pages": max(1, -(-total // size))}


SORTABLE = ("segmento", "linea", "rango_plazo_inferior", "rango_monto_inferior", "opex_ea")  # MPP_002: lista blanca
DEFAULT_SORT = ("segmento", "asc")  # CA4 de VIV_018: orden de la HU


class GetOpexHomeLoanParamsUseCase:
    def __init__(self, repository: OpexHomeLoanRepository):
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
        rows, total = self.repo.get_all(filters, req)  # MPP_002: filtro, orden y pagina los resuelve la base
        items = [dict(dataclasses.asdict(r), opex_ea=format_opex(r.opex_ea), fecha_cargue=iso(r.fecha_cargue)) for r in rows]
        out = paged(items, total, req.page, req.size)
        out["sort"], out["dir"] = req.sort, req.direction
        last = self.repo.get_last_load()  # CA1: usuario, fecha y hora (UTC)
        out["ultimo_cargue"] = {"usuario": last.usuario, "fecha_hora": iso(last.fecha_hora)} if last else None
        return out
