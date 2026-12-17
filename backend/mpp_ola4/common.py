"""Piezas comunes de cargue Excel de la Ola 4 (sin disco ni red). Reutiliza el lector xlsx del piloto."""
import unicodedata
from dataclasses import dataclass, field

from mpp_opex.xlsx_reader import XlsxError, read_rows

from . import config


@dataclass
class LoadResult:
    ok: bool
    loaded: int = 0
    replaced: int = 0
    errors: list = field(default_factory=list)
    fecha_hora: str = None

    def to_dict(self):
        return {"ok": self.ok, "registros_cargados": self.loaded, "registros_reemplazados": self.replaced,
                "errores": self.errors, "fecha_hora": self.fecha_hora}


def err(code, message, fila=None, columna=None):
    return {"codigo": code, "mensaje": message, "fila": fila, "columna": columna}


def norm(value):
    return unicodedata.normalize("NFC", str(value)).strip()


def is_blank(v):
    return v is None or (isinstance(v, str) and v.strip() == "")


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
