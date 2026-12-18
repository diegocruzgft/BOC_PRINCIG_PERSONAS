"""Funciones puras de lectura y formato de valores de celda (Excel) compartidas por los casos de uso de cargue y de
consulta de los parametros de Vivienda. Sin acceso a disco, red ni base de datos; no conocen entidades ni repositorios.
Reglas HU (4 decimales, rangos, Si/No) y NO_DEFINIDO D13 (coma decimal rechazada)."""
import re
import unicodedata
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

import config

INT32_MAX = 2**31 - 1
INT64_MAX = 2**63 - 1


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
    """Entero de una columna declarada (HomeLoanParamColumn): hasta INT32_MAX solo se exige >= 0; con rango propio, [lo, hi]."""
    if col.hi >= INT32_MAX:
        return parse_int(v, int(col.hi))
    return parse_int_range(v, int(col.lo), int(col.hi))


def parse_pct_points(v):
    """-> (Decimal, error). Porcentaje 0..100 EN PUNTOS (piloto VIV_018, OPEX_EA). Acepta 12.5, '12.5', '12.5%' (punto
    decimal; SIN convertir fracciones: 0.125 significa 0.125 %). NO_DEFINIDO D13: coma decimal rechazada; maximo de
    decimales = OPEX_EA_MAX_DECIMALS."""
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


def parse_bool(v):
    """-> (bool, error). Acepta Si / Sí / No (sin distinguir mayusculas ni tildes) y los booleanos de Excel."""
    if isinstance(v, bool):
        return v, None
    if isinstance(v, str):
        t = "".join(ch for ch in unicodedata.normalize("NFD", v.strip().casefold()) if unicodedata.category(ch) != "Mn")
        if t == "si":
            return True, None
        if t == "no":
            return False, None
    return None, "debe ser Sí o No"


def format_pct_points(d):
    return format(Decimal(d).normalize(), "f")


def format_pct(d):
    d = Decimal(d)
    return "0" if d == 0 else format(d.normalize(), "f")
