"""Configuracion de los tipos de parametro. Patron del molde: CONFIG_JSON_<TIPO> con VALID_COLUMNS (viene de variable de
entorno si existe) y VIEWS_BY_PARAM_TYPE. Los tipos se declaran en specs.py; aqui solo lo que cambia por ambiente.
NO_DEFINIDO: nombre de cada tipo (D7); el del piloto es 'opex_vivienda'."""
import json
import os

from . import specs

PARAM_TYPE = "opex_vivienda"  # tipo por defecto (piloto VIV_018): se conserva para compatibilidad
PAGE_SIZE = 10  # HU CA3 (fijo)


def env(name, default=None):
    return os.environ.get(name, default)


def config_json(spec):
    """CONFIG_JSON_<TIPO> del entorno, si existe; si no, el predeterminado salido del spec (patron CONFIG_JSON_*)."""
    raw = env("CONFIG_JSON_" + spec.param_type.upper())
    return json.loads(raw) if raw else {"VALID_COLUMNS": [c.name for c in spec.columns]}


def valid_columns(spec):
    """Encabezados del Excel, en el orden de las columnas del spec (la posicion i corresponde a spec.columns[i])."""
    cols = config_json(spec)["VALID_COLUMNS"]
    if len(cols) != len(spec.columns):
        raise ValueError("CONFIG_JSON_%s: se esperaban %d columnas" % (spec.param_type.upper(), len(spec.columns)))
    return cols


CONFIG_JSON_OPEX_VIVIENDA = config_json(specs.OPEX_VIVIENDA)  # compatibilidad con el piloto

# Vista de la grilla por tipo de parametro (patron VIEWS_BY_PARAM_TYPE del backend real)
VIEWS_BY_PARAM_TYPE = {s.param_type: s.view for s in specs.SPECS.values()}


def producto_vivienda():
    return env("PRODUCTO_VIVIENDA", "VIVIENDA")  # codigo de producto contra el que se valida el plazo


def opex_max_decimals():
    return int(env("OPEX_EA_MAX_DECIMALS", "4"))  # NO_DEFINIDO D13: 4 decimales segun regla comun de Kora


def pct_max_decimals():
    return int(env("PCT_MAX_DECIMALS", "4"))  # Ola 2: "porcentajes como decimal con 4 decimales"


def max_errors():
    return int(env("MAX_ERRORS_REPORTED", "100"))
