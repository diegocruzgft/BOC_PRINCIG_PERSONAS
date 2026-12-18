"""Piezas neutrales compartidas por los casos de uso de parametros administrables (Ola 4: TO_114 y TO_116): lectura del Excel de
cargue, errores por fila, resultado del cargue y paginacion. Sin SQL ni HTTP. (En el real existen equivalentes en los casos de uso
de cargue actuales: reutilizarlos por nombre y borrar esta copia.)"""
import unicodedata
from decimal import Decimal
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

import config
from domain.exceptions import InvalidRequest
from utils.xlsx_reader import XlsxError, read_rows


@dataclass
class LoadResult:
    ok: bool
    loaded: int = 0
    replaced: int = 0
    errors: list = field(default_factory=list)
    fecha_hora: Optional[str] = None

    def to_dict(self):
        return {"ok": self.ok, "registros_cargados": self.loaded, "registros_reemplazados": self.replaced,
                "errores": self.errors, "fecha_hora": self.fecha_hora}


def iso(dt: Optional[datetime]) -> Optional[str]:
    """Formato de fecha del contrato de la API (UTC, AAAA-MM-DDThh:mm:ssZ)."""
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ") if dt else None


def err(code, message, fila=None, columna=None):
    return {"codigo": code, "mensaje": message, "fila": fila, "columna": columna}


def norm(value):
    return unicodedata.normalize("NFC", str(value)).strip()


def is_blank(v):
    return v is None or (isinstance(v, str) and v.strip() == "")


def cell_text(v):
    """Celda del Excel -> texto para el SP (None si esta vacia). Numeros de Excel: 1.0 -> "1"; 0.9 -> "0.9" (sin notacion cientifica)."""
    if is_blank(v):
        return None
    if isinstance(v, bool):
        return str(v)
    if isinstance(v, float):
        return str(int(v)) if v.is_integer() else format(Decimal(repr(v)), "f")
    return norm(v)


def read_table(data, valid_columns):
    """bytes xlsx -> (filas, errores). filas = [(numero_fila_excel, {columna: valor})] sin filas vacias.
    Errores de estructura: vacio, columna faltante o duplicada, sin registros. Columnas adicionales: se ignoran."""
    try:
        rows = read_rows(data)
    except XlsxError as exc:
        return [], [err("ESTRUCTURA_INVALIDA", str(exc))]
    start = next((i for i, r in enumerate(rows) if any(not is_blank(c) for c in r)), None)
    if start is None:
        return [], [err("ESTRUCTURA_INVALIDA", "El archivo esta vacio")]
    header_row = start + 1
    header = [None if is_blank(c) else norm(c) for c in rows[start]]
    seen, dups = {}, []
    for i, name in enumerate(header):
        if name is None:
            continue
        if name in seen and name not in dups:
            dups.append(name)
        seen.setdefault(name, i)
    errors = [err("COLUMNA_DUPLICADA", "La columna '%s' esta duplicada en el archivo" % n, fila=header_row, columna=n)
              for n in dups]
    errors += [err("COLUMNA_FALTANTE", "Falta la columna obligatoria '%s'" % c, fila=header_row, columna=c)
               for c in valid_columns if norm(c) not in seen]
    if errors:
        return [], errors
    out = []
    for n, row in enumerate(rows[start + 1:], start=header_row + 1):
        cells = {c: (row[seen[norm(c)]] if seen[norm(c)] < len(row) else None) for c in valid_columns}
        if all(is_blank(v) for v in cells.values()):
            continue
        out.append((n, cells))
    if not out:
        return [], [err("ESTRUCTURA_INVALIDA", "El archivo no tiene registros")]
    return out, []


def cap_errors(errors):
    limit = config.max_errors()
    if len(errors) >= limit:
        return errors[:limit] + [err("DEMASIADOS_ERRORES", "Se muestran los primeros %d errores" % limit)]
    return errors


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
