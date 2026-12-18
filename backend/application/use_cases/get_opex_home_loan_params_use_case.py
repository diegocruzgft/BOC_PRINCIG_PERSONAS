"""Caso de uso de consulta de la grilla OPEX Vivienda (get-params). Solo lectura. Sin SQL."""
import dataclasses

import config
from application.use_cases.load_opex_home_loan_params_use_case import INT32_MAX, INT64_MAX, format_opex, iso, norm, parse_int
from domain.exceptions import InvalidRequest
from infrastructure.repositories.opex_home_loan_repository import OpexHomeLoanRepository


def parse_page(value):
    try:
        page = int(value or 1)
    except (TypeError, ValueError):
        raise InvalidRequest("El parametro page debe ser un entero mayor o igual a 1")
    if page < 1:
        raise InvalidRequest("El parametro page debe ser un entero mayor o igual a 1")
    return page


def paged(items, total, page, size):
    return {"items": items, "page": page, "page_size": size, "total": total,
            "total_pages": max(1, -(-total // size))}


class GetOpexHomeLoanParamsUseCase:
    def __init__(self, repository: OpexHomeLoanRepository):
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
        rows, total = self.repo.get_all(filters, page, config.PAGE_SIZE)
        items = [dict(dataclasses.asdict(r), opex_ea=format_opex(r.opex_ea), fecha_cargue=iso(r.fecha_cargue)) for r in rows]
        out = paged(items, total, page, config.PAGE_SIZE)
        last = self.repo.get_last_load()  # CA1: usuario, fecha y hora (UTC)
        out["ultimo_cargue"] = {"usuario": last.usuario, "fecha_hora": iso(last.fecha_hora)} if last else None
        return out
