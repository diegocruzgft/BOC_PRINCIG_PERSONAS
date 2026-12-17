"""MPP_002 Evolucion Grid: paginacion, orden y filtro del lado del servidor, comun a TODAS las grillas (principal y anidada).
Es declarativo: cada parametro solo dice que campos se pueden ordenar. Supuestos S002-1..S002-4 (pendientes de validar).
Parametros de la consulta (get-params): page (>=1), size (10|30|50, por defecto 10), sort (campo permitido), dir (asc|desc).
Respuesta: items, page, page_size, page_sizes, total (de la base, con el filtro aplicado), total_pages, sort, dir."""
from dataclasses import dataclass

from . import config


class InvalidRequest(Exception):
    pass


@dataclass
class PageRequest:
    page: int
    size: int
    sort: str      # campo de orden principal
    direction: str  # 'asc' | 'desc' (solo del campo principal; el resto del orden por defecto se mantiene como desempate)


def _int(value, name, minimum=1):
    try:
        n = int(value)
    except (TypeError, ValueError):
        raise InvalidRequest("El parametro %s debe ser un entero mayor o igual a %d" % (name, minimum))
    if n < minimum:
        raise InvalidRequest("El parametro %s debe ser un entero mayor o igual a %d" % (name, minimum))
    return n


def parse_page_request(query, sortable, default_sort):
    """query: dict de str. sortable: campos ordenables (lista blanca; evita inyeccion en el ORDER BY).
    default_sort: (campo, direccion) cuando no llega sort."""
    page = _int(query.get("page") or 1, "page")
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
    """Valida el minimo de caracteres solo si el interruptor del servidor esta encendido (config.enforce_min_chars_server)."""
    if value and config.enforce_min_chars_server() and len(value) < config.FILTER_MIN_CHARS:
        raise InvalidRequest("El filtro %s requiere al menos %d caracteres" % (name, config.FILTER_MIN_CHARS))


def build_page(items, total, req):
    return {"items": items, "page": req.page, "page_size": req.size, "page_sizes": list(config.PAGE_SIZES),
            "total": total, "total_pages": max(1, -(-total // req.size)), "sort": req.sort, "dir": req.direction}


def order_in_memory(rows, key_funcs, default_order, req):
    """Orden estable: primero el orden por defecto (desempate) y luego el campo pedido (reverse conserva la estabilidad)."""
    rows = sorted(rows, key=lambda r: tuple(key_funcs[f](r) for f in default_order))
    if req.sort != default_order[0] or req.direction != "asc":
        rows.sort(key=key_funcs[req.sort], reverse=(req.direction == "desc"))
    return rows


def paginate_in_memory(rows, req, key_funcs, default_order):
    """Pagina una lista ya filtrada. Lo usan los adaptadores en memoria y la grilla anidada (S002-4: mismo comportamiento).
    -> (items de la pagina, total)."""
    rows = order_in_memory(rows, key_funcs, default_order, req)
    start = (req.page - 1) * req.size
    return rows[start:start + req.size], len(rows)


def sql_order_by(req, columns, default_order):
    """ORDER BY seguro para SQL: solo nombres de columna de la lista blanca `columns` (campo -> columna)."""
    first = "%s %s" % (columns[req.sort], req.direction.upper())
    rest = ["%s ASC" % columns[f] for f in default_order if f != req.sort]
    return "ORDER BY " + ", ".join([first] + rest)
