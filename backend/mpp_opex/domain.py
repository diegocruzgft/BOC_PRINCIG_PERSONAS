"""Logica pura de HU-VIV_018: validacion del archivo y formato de valores. Sin acceso a disco, red ni base de datos."""
import re
import unicodedata
from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from . import config
from .specs import CATALOGS, INT32_MAX, INT64_MAX, SPECS  # noqa: F401  (INT*_MAX se reexportan por compatibilidad)
from .xlsx_reader import XlsxError, read_rows

DUP_MESSAGE = "El registro que intenta cargar ya existe para la llave {key}"  # S0: pendiente de validacion del negocio


@dataclass
class Catalogs:
    """Valores vigentes leidos de la base (nunca listas fijas). `plazos`: plazos del producto fijo (PRODUCTO_PLAZOS);
    `extra`: los demas catalogos por nombre (destinos, tipos_tasa, clusters, ...) y 'plazos_por_producto'."""
    segmentos: list
    lineas: list
    plazos: set
    extra: dict = field(default_factory=dict)

    def get(self, name):
        if name in ("segmentos", "lineas"):
            return getattr(self, name)
        return self.extra.get(name, [])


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


def parse_int(v, upper):
    """-> (valor, error). Entero >= 0 (plazo y monto de la HU). Acepta 12, '12', 12.0; rechaza 12.5, 'abc'."""
    if isinstance(v, bool):
        return None, "debe ser un entero"
    if isinstance(v, str):
        s = v.strip()
        if not re.fullmatch(r"[+-]?\d+", s):
            return None, "debe ser un entero"
        n = int(s)
    elif isinstance(v, (int, float)):
        if isinstance(v, float) and not v.is_integer():
            return None, "debe ser un entero"
        n = int(v)
    else:
        return None, "debe ser un entero"
    if n < 0:
        return None, "debe ser mayor o igual a 0"
    if n > upper:
        return None, "supera el maximo almacenable"
    return n, None


def parse_int_range(v, lo, hi):
    """-> (valor, error). Entero en [lo, hi] (p. ej. score y plazo de 0 a 1000)."""
    n, e = parse_int(v, hi)
    if e == "debe ser un entero":
        return None, e
    if n is None:  # parse_int rechazo un negativo o un valor sobre `hi`
        return None, "debe estar entre %d y %d" % (lo, hi)
    if n < lo:
        return None, "debe estar entre %d y %d" % (lo, hi)
    return n, None


def parse_int_col(v, col):
    if col.hi >= INT32_MAX:
        return parse_int(v, int(col.hi))
    return parse_int_range(v, int(col.lo), int(col.hi))


def parse_opex(v):
    """-> (Decimal, error). Porcentaje 0..100 EN PUNTOS (piloto VIV_018). Acepta 12.5, '12.5', '12.5%' (punto decimal; SIN
    convertir fracciones: 0.125 significa 0.125 %). NO_DEFINIDO D13: coma decimal rechazada; maximo de decimales =
    OPEX_EA_MAX_DECIMALS."""
    if isinstance(v, bool):
        return None, "debe ser un numero decimal o porcentaje"
    try:
        if isinstance(v, str):
            s = v.strip()
            if s.endswith("%"):
                s = s[:-1].strip()
            if not re.fullmatch(r"[+-]?(\d+(\.\d*)?|\.\d+)", s):
                return None, "debe ser un numero decimal o porcentaje (punto decimal, ej. 12.5 o 12.5%)"
            d = Decimal(s)
        elif isinstance(v, (int, float)):
            d = Decimal(repr(v))
        else:
            return None, "debe ser un numero decimal o porcentaje"
    except InvalidOperation:
        return None, "debe ser un numero decimal o porcentaje"
    if not d.is_finite() or d < 0 or d > 100:
        return None, "debe estar entre 0 y 100"
    if -d.normalize().as_tuple().exponent > config.opex_max_decimals():
        return None, "admite maximo %d decimales" % config.opex_max_decimals()
    return d, None


def _pct_text(d):
    return format((d * 100).normalize(), "f") + "%"


def parse_pct(v, lo, hi, round4=False):
    """-> (Decimal fraccion, error). Porcentaje guardado como FRACCION (0.125 = 12,5 %) en [lo, hi], con 4 decimales
    (PCT_MAX_DECIMALS). Acepta la celda numerica 0.125 (asi guarda Excel un 12,5 %), el texto '0.125' y el texto '12.5%'
    (se divide entre 100). Un numero sin '%' fuera de [lo, hi] se rechaza, no se reinterpreta como puntos. Coma decimal
    rechazada. round4: redondea (mitad hacia arriba) en lugar de rechazar los decimales sobrantes."""
    msg_range = "debe estar entre %s y %s (decimal entre %s y %s, o con signo %%)" % (_pct_text(lo), _pct_text(hi), lo, hi)
    if isinstance(v, bool):
        return None, "debe ser un numero decimal o porcentaje"
    try:
        if isinstance(v, str):
            s = v.strip()
            pct = s.endswith("%")
            if pct:
                s = s[:-1].strip()
            if not re.fullmatch(r"[+-]?(\d+(\.\d*)?|\.\d+)", s):
                return None, "debe ser un numero decimal o porcentaje (punto decimal, ej. 0.125 o 12.5%)"
            d = Decimal(s) / (100 if pct else 1)
        elif isinstance(v, (int, float)):
            d = Decimal(repr(v))
        else:
            return None, "debe ser un numero decimal o porcentaje"
    except InvalidOperation:
        return None, "debe ser un numero decimal o porcentaje"
    if not d.is_finite():
        return None, "debe ser un numero decimal o porcentaje"
    n = config.pct_max_decimals()
    if -d.normalize().as_tuple().exponent > n:
        if not round4:
            return None, "admite maximo %d decimales" % n
        d = d.quantize(Decimal(1).scaleb(-n), rounding=ROUND_HALF_UP)
    if d < lo or d > hi:
        return None, msg_range
    return (d + 0), None  # +0 convierte -0 en 0


BOOL_TRUE, BOOL_FALSE = ("si",), ("no",)


def parse_bool(v):
    """-> (bool, error). Acepta Si / Sí / No (sin distinguir mayusculas ni tildes) y los booleanos de Excel."""
    if isinstance(v, bool):
        return v, None
    if isinstance(v, str):
        t = "".join(ch for ch in unicodedata.normalize("NFD", v.strip().casefold()) if unicodedata.category(ch) != "Mn")
        if t in BOOL_TRUE:
            return True, None
        if t in BOOL_FALSE:
            return False, None
    return None, "debe ser Sí o No"


def format_opex(d):
    return format(Decimal(d).normalize(), "f")


def format_pct(d):
    d = Decimal(d)
    return "0" if d == 0 else format(d.normalize(), "f")


def format_value(col, v):
    """Texto de un valor para mensajes, llave y respuesta de la grilla."""
    if col.kind == "bool":
        return "Sí" if v else "No"
    if col.kind == "pct":
        return format_pct(v)
    if col.kind == "pct_points":
        return format_opex(v)
    return str(v)


def key_text(rec, spec=None):
    spec = spec or SPECS[config.PARAM_TYPE]
    return " - ".join(format_value(spec.col(f), rec[f]) for f in spec.key_fields)


def sort_key(spec, rec):
    """Orden ascendente de la HU: texto alfabetico (sin distinguir mayusculas), numericos por valor, Si antes que No."""
    out = []
    for f in spec.sort:
        c, v = spec.col(f), rec[f]
        out.append((0 if v else 1) if c.kind == "bool" else v.casefold() if isinstance(v, str) else v)
    return tuple(out)


def validate_file(data, catalogs, spec=None):
    """bytes xlsx + catalogos -> (registros, errores). Si errores no esta vacia NO se debe cargar nada."""
    spec = spec or SPECS[config.PARAM_TYPE]
    try:
        rows = read_rows(data)
    except XlsxError as exc:
        return [], [err("ESTRUCTURA_INVALIDA", str(exc))]
    start = next((i for i, r in enumerate(rows) if any(not is_blank(c) for c in r)), None)
    if start is None:
        return [], [err("ESTRUCTURA_INVALIDA", "El archivo esta vacio")]
    header_row = start + 1  # numero de fila Excel del encabezado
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
    valid = config.valid_columns(spec)
    errors += [err("COLUMNA_FALTANTE", "Falta la columna obligatoria '%s'" % c, fila=header_row, columna=c)
               for c in valid if norm(c) not in seen]
    if errors:
        return [], errors
    if len(rows) == start + 1:
        return [], [err("ESTRUCTURA_INVALIDA", "El archivo no tiene registros")]
    named = list(zip(spec.columns, valid))  # (Col, encabezado vigente)
    idx = {c.field: seen[norm(h)] for c, h in named}  # columnas adicionales: se ignoran
    cats = {c.field: {norm(s).casefold(): s for s in catalogs.get(c.catalog)} for c, _ in named if c.kind == "catalog"}
    plazos_pp = catalogs.extra.get("plazos_por_producto", {})
    records, keys = [], {}
    limit = config.max_errors()
    for n, row in enumerate(rows[start + 1:], start=header_row + 1):  # n = fila Excel
        cells = {f: (row[i] if i < len(row) else None) for f, i in idx.items()}
        if all(is_blank(c) for c in cells.values()):
            continue
        rec, row_errors = {}, []
        for c, h in named:
            if is_blank(cells[c.field]):
                row_errors.append(err("VALOR_AUSENTE", "El campo '%s' es obligatorio" % h, columna=h))
        for c, h in named:
            v = cells[c.field]
            if is_blank(v):
                continue
            if c.kind == "catalog":
                text = norm(v)
                rec[c.field] = cats[c.field].get(text.casefold())
                if rec[c.field] is None:
                    rec[c.field] = text
                    row_errors.append(err("FUERA_DE_CATALOGO", "El valor '%s' de '%s' no existe en %s" % (text, h, CATALOGS[c.catalog][0]), columna=h))
                continue
            if c.kind == "int":
                val, e = parse_int_col(v, c)
            elif c.kind == "pct":
                val, e = parse_pct(v, c.lo, c.hi, c.round4)
            elif c.kind == "pct_points":
                val, e = parse_opex(v)
            else:
                val, e = parse_bool(v)
            if e:
                row_errors.append(err("VALOR_INVALIDO", "'%s' %s" % (h, e), columna=h))
            else:
                rec[c.field] = val
        for c, h in named:
            if c.plazo_de_producto and c.field in rec and rec[c.field] not in catalogs.plazos:
                row_errors.append(err("FUERA_DE_CATALOGO", "El plazo %s de '%s' no existe en PRODUCTO_PLAZOS" % (rec[c.field], h), columna=h))
            if (c.plazo_con and c.field in rec and c.plazo_con in rec
                    and cats[c.plazo_con].get(rec[c.plazo_con].casefold()) is not None  # producto valido
                    and rec[c.field] not in set(plazos_pp.get(rec[c.plazo_con], []))):
                row_errors.append(err("FUERA_DE_CATALOGO", "El plazo %s de '%s' no existe en PRODUCTO_PLAZOS para el producto '%s'" % (rec[c.field], h, rec[c.plazo_con]), columna=h))
        if all(k in rec for k in spec.key_fields):
            k = tuple(rec[x].casefold() if isinstance(rec[x], str) else rec[x] for x in spec.key_fields)
            if k in keys:
                row_errors.append(err("LLAVE_DUPLICADA", DUP_MESSAGE.format(key=key_text(rec, spec))))
            else:
                keys[k] = n
        for e in row_errors:
            e["fila"] = n
        errors += row_errors
        records.append(rec)
        if len(errors) >= limit:
            errors = errors[:limit]
            errors.append(err("DEMASIADOS_ERRORES", "Se muestran los primeros %d errores" % limit))
            break
    if not errors and not records:
        return [], [err("ESTRUCTURA_INVALIDA", "El archivo no tiene registros")]
    return ([] if errors else records), errors
