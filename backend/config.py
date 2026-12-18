"""Configuracion de los tipos de parametro de Vivienda. Patron del molde: CONFIG_JSON_<TIPO> con VALID_COLUMNS (viene de
variable de entorno si existe; el predeterminado son los encabezados que declara el caso de uso de cargue de cada tipo) y
VIEWS_BY_PARAM_TYPE. NO_DEFINIDO: nombre de cada tipo (D7); el del piloto es 'opex_vivienda'."""
import json
import os

PARAM_TYPE = "opex_vivienda"  # tipo del piloto VIV_018 (compatibilidad)
PAGE_SIZE = 10  # HU CA3 (fijo)

# Vista de la grilla por tipo de parametro (patron VIEWS_BY_PARAM_TYPE del backend real). Vistas y SP nuevos en ADMMPP_PR.
# VIV_014, VIV_015 y VIV_016 YA EXISTEN en la BD real: sus vistas estan en ADMMPP (VW_VIV_FACTOR_AJUSTE_FTP segun la referencia;
# el esquema de las de VIV_015/016 se asume igual: confirmar).
VIEWS_BY_PARAM_TYPE = {
    "opex_vivienda": "ADMMPP_PR.VW_VIV_TASAS_OPEX",                        # VIV_018
    "cumplimiento_ro_vivienda": "ADMMPP_PR.VW_VIV_AJU_CUMPLMNT_RO",        # VIV_022
    "cor_pi_vivienda": "ADMMPP.VW_VIV_COSTO_RIESGO_PI",                    # VIV_016 (real)
    "cor_score_vivienda": "ADMMPP.VW_VIV_COSTO_RIESGO",                       # VIV_015 (real)
    "otros_ing_egr_vivienda": "ADMMPP_PR.VW_VIV_OTROS_ING_EGR",            # VIV_019
    "ro_vivienda": "ADMMPP_PR.VW_VIV_RENTAB_OBJ",                          # VIV_021
    "factor_ajuste_ftp_vivienda": "ADMMPP.VW_VIV_FACTOR_AJUSTE_FTP",       # VIV_014 (real)
}


def env(name, default=None):
    return os.environ.get(name, default)


def config_json(param_type, default_columns):
    """CONFIG_JSON_<TIPO> del entorno, si existe; si no, el predeterminado (patron CONFIG_JSON_*)."""
    raw = env("CONFIG_JSON_" + param_type.upper())
    return json.loads(raw) if raw else {"VALID_COLUMNS": list(default_columns)}


def valid_columns(param_type, default_columns):
    """Encabezados del Excel, en el orden de las columnas declaradas (la posicion i corresponde a la columna i)."""
    cols = config_json(param_type, default_columns)["VALID_COLUMNS"]
    if len(cols) != len(default_columns):
        raise ValueError("CONFIG_JSON_%s: se esperaban %d columnas" % (param_type.upper(), len(default_columns)))
    return cols


def producto_vivienda():
    return env("PRODUCTO_VIVIENDA", "VIVIENDA")  # codigo de producto contra el que se valida el plazo


def opex_max_decimals():
    return int(env("OPEX_EA_MAX_DECIMALS", "4"))  # NO_DEFINIDO D13: 4 decimales segun regla comun de Kora


def pct_max_decimals():
    return int(env("PCT_MAX_DECIMALS", "4"))  # Ola 2: "porcentajes como decimal con 4 decimales"


def max_errors():
    return int(env("MAX_ERRORS_REPORTED", "100"))
