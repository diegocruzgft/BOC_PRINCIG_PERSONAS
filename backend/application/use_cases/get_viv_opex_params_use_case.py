"""Caso de uso de consulta de la grilla de OPEX Vivienda (get-params, HU VIV_018 CA1, CA3, CA4, CA6). Solo lectura. Sin SQL.
Filtros de texto: contiene, sin distinguir mayusculas. Numericos: igualdad exacta. El ultimo cargue (usuario y fecha UTC)
sale de la propia tabla (STR_USUARIO_CREACION / DTM_FECHA_CREACION): el cargue reemplaza todo con la misma fecha."""
import re
import unicodedata
from datetime import datetime
from decimal import Decimal
from typing import Optional

import config
from domain.exceptions import InvalidRequest

INT32_MAX = 2**31 - 1
INT64_MAX = 2**63 - 1


def iso(dt: Optional[datetime]) -> Optional[str]:
    """Formato de fecha del contrato de la API (UTC, AAAA-MM-DDThh:mm:ssZ)."""
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ") if dt else None


def norm(value):
    return unicodedata.normalize("NFC", str(value)).strip()


def format_opex(d):
    return format(Decimal(d).normalize(), "f")


def parse_int(v, upper):
    """-> (valor, error). Entero >= 0 (plazo y monto de la HU)."""
    s = str(v).strip()
    if not re.fullmatch(r"[+-]?\d+", s):
        return None, "debe ser un entero"
    n = int(s)
    if n < 0:
        return None, "debe ser mayor o igual a 0"
    if n > upper:
        return None, "supera el maximo almacenable"
    return n, None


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


class GetVivOpexParamsUseCase:
    def __init__(self, repository):
        self.repo = repository

    def execute(self, query):
        """query: dict de str (page, segmento, linea, rango_plazo_inferior, rango_monto_inferior)."""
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
            n, e = parse_int(v, upper)
            if e:
                raise InvalidRequest("El filtro %s %s" % (f, e))
            filters[f] = n
        rows, total = self.repo.get_all(filters, page, config.PAGE_SIZE)
        items = [dict(r, opex_ea=format_opex(r["opex_ea"]), fecha_cargue=iso(r["fecha_cargue"])) for r in rows]
        out = paged(items, total, page, config.PAGE_SIZE)
        last = self.repo.get_last_load()  # CA1: usuario, fecha y hora (UTC)
        out["ultimo_cargue"] = {"usuario": last["usuario"], "fecha_hora": iso(last["fecha_hora"])} if last else None
        return out
