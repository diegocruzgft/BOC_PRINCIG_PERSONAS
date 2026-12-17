"""Configuracion del tipo de parametro. Patron del molde: CONFIG_JSON_<TIPO> con VALID_COLUMNS (viene de variable de
entorno si existe) y VIEWS_BY_PARAM_TYPE. NO_DEFINIDO: nombre del tipo ('opex_vivienda'), D7."""
import json
import os

PARAM_TYPE = "opex_vivienda"

# --- MPP_002 (grilla del lado del servidor). Supuestos S002-1..S002-3: pendientes de validar con el negocio. ---
PAGE_SIZES = (10, 30, 50)       # MPP_002 criterio 1: paginacion de 10, 30 y 50 registros
DEFAULT_PAGE_SIZE = 10          # S002-1: tamano por defecto
PAGE_SIZE = DEFAULT_PAGE_SIZE   # alias del piloto VIV_018 (auditoria y pruebas previas)
FILTER_DEBOUNCE_MS = 300        # S002-2: espera sin teclear antes de consultar (la aplica el front)
FILTER_MIN_CHARS = 2            # S002-2: minimo de caracteres para filtrar mientras se escribe (la aplica el front)
TARGET_SECONDS_PER_PAGE = 3     # S002-3: objetivo de rendimiento (< 3 s por pagina); solo medible con el banco

_DEFAULT_CONFIG = {
    # NO_DEFINIDO D13: nombres exactos de columna; se toman tal cual la HU (guion bajo; "Línea" con tilde).
    "VALID_COLUMNS": ["Segmento", "Línea", "Rango_plazo_inferior", "Rango_monto_inferior", "OPEX_EA"],
}


def _load_config():
    raw = os.environ.get("CONFIG_JSON_OPEX_VIVIENDA")
    return json.loads(raw) if raw else dict(_DEFAULT_CONFIG)


CONFIG_JSON_OPEX_VIVIENDA = _load_config()

# Vista de la grilla por tipo de parametro (patron VIEWS_BY_PARAM_TYPE del backend real)
VIEWS_BY_PARAM_TYPE = {PARAM_TYPE: "ADMMPP.VW_OPEX_VIVIENDA"}

# Campos de la llave y nombre interno de cada columna del Excel
KEY_FIELDS = ("segmento", "linea", "rango_plazo_inferior", "rango_monto_inferior")
COLUMN_TO_FIELD = dict(zip(CONFIG_JSON_OPEX_VIVIENDA["VALID_COLUMNS"],
                           ("segmento", "linea", "rango_plazo_inferior", "rango_monto_inferior", "opex_ea")))


def env(name, default=None):
    return os.environ.get(name, default)


def producto_vivienda():
    return env("PRODUCTO_VIVIENDA", "VIVIENDA")  # codigo de producto contra el que se valida el plazo


def opex_max_decimals():
    return int(env("OPEX_EA_MAX_DECIMALS", "4"))  # NO_DEFINIDO D13: 4 decimales segun regla comun de Kora


def max_errors():
    return int(env("MAX_ERRORS_REPORTED", "100"))


def enforce_min_chars_server():
    """Interruptor unico de la validacion de FILTER_MIN_CHARS tambien en el servidor (por defecto apagado: S002-2 habla
    del comportamiento al escribir, es decir del front; el servidor acepta cualquier longitud). 1/true para encender."""
    return env("ENFORCE_FILTER_MIN_CHARS_SERVER", "0").lower() in ("1", "true", "yes")
