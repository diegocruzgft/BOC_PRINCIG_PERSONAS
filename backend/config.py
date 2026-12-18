"""Configuracion del tipo de parametro. Patron del molde: CONFIG_JSON_<TIPO> con VALID_COLUMNS (viene de variable de
entorno si existe) y VIEWS_BY_PARAM_TYPE. NO_DEFINIDO: nombre del tipo ('opex_vivienda'), D7."""
import json
import os

PARAM_TYPE = "opex_vivienda"
PAGE_SIZE = 10  # HU CA3 (fijo)

_DEFAULT_CONFIG = {
    # NO_DEFINIDO D13: nombres exactos de columna; se toman tal cual la HU (guion bajo; "Línea" con tilde).
    "VALID_COLUMNS": ["Segmento", "Línea", "Rango_plazo_inferior", "Rango_monto_inferior", "OPEX_EA"],
}


def _load_config():
    raw = os.environ.get("CONFIG_JSON_OPEX_VIVIENDA")
    return json.loads(raw) if raw else dict(_DEFAULT_CONFIG)


CONFIG_JSON_OPEX_VIVIENDA = _load_config()

# Vista de la grilla por tipo de parametro (patron VIEWS_BY_PARAM_TYPE del backend real)
VIEWS_BY_PARAM_TYPE = {PARAM_TYPE: "ADMMPP_PR.VW_VIV_TASAS_OPEX"}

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
