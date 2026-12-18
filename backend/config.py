"""Configuracion del tipo de parametro. Patron del molde: CONFIG_JSON_<TIPO> con VALID_COLUMNS (viene de variable de
entorno si existe) y VIEWS_BY_PARAM_TYPE. NO_DEFINIDO: nombre del tipo ('opex_vivienda'), D7."""
import json
import os
from decimal import Decimal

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


# ---- HU-VIV_020 RP Actual Vivienda (entidad CurrentWeightedProfitabilityHomeLoan; equivalente real de LI: cwp) ----
CWP_PARAM_TYPE = "rp_actual_vivienda"  # NO_DEFINIDO: nombre del tipo (el real equivalente de LI es 'cwp')
VIEWS_BY_PARAM_TYPE[CWP_PARAM_TYPE] = "ADMMPP_PR.VW_VIV_TASAS_RENTAB_POND_ACT"

# Nombres exactos de la HU. Equivalentes a CONFIG_JSON_CWP de Libre Inversion mas Linea (S020-4).
_CWP_DEFAULT_CONFIG = {
    "VALID_COLUMNS": ["Segmento", "Línea", "Rango_inferior_RP_actual", "Clúster", "Rango_cluster", "Piso_RP_actual",
                      "Techo_RP_actual", "Parametro_ponderacion_portafolio_actual",
                      "Parametro_ponderacion_portafolio_nuevo"],
}
CWP_FIELDS = ("segmento", "linea", "rango_inferior", "cluster", "rango_cluster", "piso", "techo", "pond_actual", "pond_nuevo")
CWP_KEY_FIELDS = ("segmento", "linea", "rango_inferior", "cluster", "rango_cluster")  # CA2 (S0 usa estos 5 valores)
CWP_TEXT_FIELDS = ("segmento", "linea", "cluster", "rango_cluster")
CWP_PCT_FIELDS = ("rango_inferior", "piso", "techo", "pond_actual", "pond_nuevo")

# UNICO LUGAR PARA ACTIVAR/DESACTIVAR las validaciones "por confirmar" (S020-2, S020-5, S020-6): cwp_flags().
# Cada bandera se puede sobreescribir con la variable de entorno RP_ACTUAL_FLAGS_JSON (JSON parcial), p. ej.
#   RP_ACTUAL_FLAGS_JSON='{"escala_estricta": false, "validar_piso_le_techo": true}'
# Se leen en cada llamada (no al importar) para que las pruebas puedan cambiarlas. Las aplica SOLO el caso de uso.
CWP_DEFAULT_FLAGS = {
    # S020-2 (POR CONFIRMAR): rechazar si un Rango_inferior_RP_actual se repite dentro del grupo de escala.
    "escala_estricta": True,
    # S020-2 literal: la escala se evalua dentro de cada Clúster y Rango_cluster. Se puede ampliar el grupo con
    # "segmento" y/o "linea" si el negocio dice que la escala es por Segmento+Línea+Clúster+Rango_cluster (pregunta abierta).
    "escala_agrupar_por": ["cluster", "rango_cluster"],
    # S020-3: ponderacion actual + nueva = 100 (en puntos porcentuales) con tolerancia 0,0001.
    "validar_ponderacion": True,
    "ponderacion_tolerancia": "0.0001",
    # S020-5 (POR CONFIRMAR): rango aceptado de Rango_inferior_RP_actual, tal como esta en la HU.
    "rango_inferior_min": "-9999999999",
    "rango_inferior_max": "100",
    # S020-6 (POR CONFIRMAR): NO se agrega Piso <= Techo. Poner true para activarla.
    "validar_piso_le_techo": False,
    "decimales": 4,
}


def cwp_flags():
    out = dict(CWP_DEFAULT_FLAGS)
    raw = os.environ.get("RP_ACTUAL_FLAGS_JSON")
    if raw:
        out.update(json.loads(raw))
    out["ponderacion_tolerancia"] = Decimal(str(out["ponderacion_tolerancia"]))
    out["rango_inferior_min"] = Decimal(str(out["rango_inferior_min"]))
    out["rango_inferior_max"] = Decimal(str(out["rango_inferior_max"]))
    return out


def cwp_valid_columns():
    raw = os.environ.get("CONFIG_JSON_RP_ACTUAL_VIVIENDA")
    return (json.loads(raw) if raw else _CWP_DEFAULT_CONFIG)["VALID_COLUMNS"]


CONFIG_JSON_RP_ACTUAL_VIVIENDA = {"VALID_COLUMNS": cwp_valid_columns()}


def cwp_column_to_field():
    return dict(zip(cwp_valid_columns(), CWP_FIELDS))
