"""Caso de uso BASE de consulta de la grilla de un parametro de Vivienda (get-params). Solo lectura. Sin SQL.
Cada parametro lo concreta en su Get<Entidad>HomeLoanParamsUseCase (misma lista de columnas que su caso de uso de cargue)."""
import dataclasses
from decimal import Decimal

import config
from application.use_cases.load_home_loan_params_use_case import format_value, iso
from domain.exceptions import InvalidRequest
from utils.value_parsers import norm, parse_bool, parse_int_col, parse_pct, parse_pct_points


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


class GetHomeLoanParamsUseCase:
    COLUMNS = ()   # las mismas del caso de uso de cargue del parametro

    def __init__(self, repository):
        self.repo = repository

    def execute(self, query):
        """query: dict de str (page y un filtro por cada columna filtrable).
        Filtros de texto: contiene, sin distinguir mayusculas. Numericos y Si/No: igualdad exacta. (NO_DEFINIDO D17)"""
        page = parse_page(query.get("page"))
        filters = {}
        for c in self.COLUMNS:
            if not c.filter:
                continue
            v = query.get(c.attr)
            if v is None or str(v).strip() == "":
                filters[c.attr] = None
            elif c.kind == "catalog":
                filters[c.attr] = norm(v)
            else:
                if c.kind == "int":
                    n, e = parse_int_col(str(v), c)
                elif c.kind == "bool":
                    n, e = parse_bool(str(v))
                elif c.kind == "pct":  # igualdad; se acepta 0.125 o 12.5% (sin rango: es un filtro)
                    n, e = parse_pct(str(v), Decimal(-1), Decimal(1))
                else:
                    n, e = parse_pct_points(str(v))
                if e:
                    raise InvalidRequest("El filtro %s %s" % (c.attr, e))
                filters[c.attr] = n
        rows, total = self.repo.get_all(filters, page, config.PAGE_SIZE)
        out = paged([self._item(r) for r in rows], total, page, config.PAGE_SIZE)
        last = self.repo.get_last_load()  # CA1: usuario, fecha y hora (UTC)
        out["ultimo_cargue"] = {"usuario": last.usuario, "fecha_hora": iso(last.fecha_hora)} if last else None
        return out

    def _item(self, entity):
        item = dataclasses.asdict(entity)
        for c in self.COLUMNS:
            if c.kind in ("pct", "pct_points", "bool"):
                item[c.attr] = format_value(c, item[c.attr])
        item["fecha_cargue"] = iso(entity.fecha_cargue)
        return item
