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


# ---------------------------------------------------------------------------------------------------------------------
# Ola 4 (SF-216): mejoras a parametros existentes. Mismo patron: CONFIG_JSON_<TIPO> (VALID_COLUMNS) y VIEWS_BY_PARAM_TYPE.
# ---------------------------------------------------------------------------------------------------------------------
SPECIAL_SEGMENTS = "special_segments"    # TO_114
COMMERCIAL_PLANT = "commercial_plant"    # TO_116


def _load_json_config(env_name, default):
    raw = os.environ.get(env_name)
    return json.loads(raw) if raw else dict(default)


# TO_114 - S114-2: columnas de CONFIG_JSON_SPECIAL_SEGMENTS (sin cambio). Nombre visible renombrado (criterio 1).
CONFIG_JSON_SPECIAL_SEGMENTS = _load_json_config("CONFIG_JSON_SPECIAL_SEGMENTS", {"VALID_COLUMNS": [
    "SEGMENTO ESPECIAL", "SEGMENTO", "DESTINO", "SEGURO CUOTA PROTEGIDA", "SEGURO VIVE LA VIDA", "TASA ESPECIAL MV",
    "FECHA VIGENCIA", "ESTADO"]})
SPECIAL_SEGMENTS_NAME = "Tasas segmentos especiales"
SPECIAL_SEGMENTS_FIELDS = ("segmento_especial", "segmento", "destino", "seguro_cuota_protegida", "seguro_vive_la_vida",
                           "tasa_especial_mv", "fecha_vigencia", "estado")
# criterio 4: orden (ascendente) y filtro por estos 5 campos
SPECIAL_SEGMENTS_SORT_FIELDS = ("segmento_especial", "segmento", "destino", "seguro_cuota_protegida", "seguro_vive_la_vida")

# TO_116 - S116-2: columnas y ORDEN de CONFIG_JSON_COMMERCIAL_PLANT (no se cambia el orden de columnas)
CONFIG_JSON_COMMERCIAL_PLANT = _load_json_config("CONFIG_JSON_COMMERCIAL_PLANT", {"VALID_COLUMNS": [
    "CÓDIGO DEL COMERCIAL", "USUARIO COMERCIAL ORIGINADOR", "ZONA COMERCIAL"]})
COMMERCIAL_PLANT_NAME = "Planta comercial personas"
COMMERCIAL_PLANT_FIELDS = ("codigo", "usuario_comercial_originador", "zona_comercial")

VIEWS_BY_PARAM_TYPE[SPECIAL_SEGMENTS] = "ADMMPP_PR.VW_TASAS_SEG_ESPECIALES"   # sandbox; real: VW_DETALLES_SEGMENTOS_ESPEC
VIEWS_BY_PARAM_TYPE[COMMERCIAL_PLANT] = "ADMMPP_PR.VW_PLANTA_COMERCIAL"       # sandbox; real: SP_GET_PLANTA_COMERCIAL
HISTORY_VIEW = "ADMMPP_PR.VW_HIST_VALOR_UNICO"  # TO_117 sandbox; real: las 5 tablas TBL_* de valor unico / auditoria existente

# TO_117 - criterio 1: los 5 parametros de valor unico (serviceType -> nombre visible) y sus productos. S117-1: LI y Vivienda;
# Valor PI maxima y Spread tasa minima existen para los dos (molde); los otros tres solo para Libre Inversion en el molde.
PRODUCT_LI, PRODUCT_VIV = "Libre Inversión", "Vivienda"
HISTORY_PARAMS = {
    "penalty_cred_acc": "Castigo abono a cuenta",
    "usury_rate": "Tasa de usura",
    "currentDeposists_percentageAv": "Porcentaje disponibilidad depósitos actuales",
    "pi_max_value": "Valor PI máxima",
    "min_rate_padlock": "Spread tasa mínima modelo",
}
HISTORY_PARAMS_PRODUCTS = {
    "penalty_cred_acc": [PRODUCT_LI], "usury_rate": [PRODUCT_LI], "currentDeposists_percentageAv": [PRODUCT_LI],
    "pi_max_value": [PRODUCT_LI, PRODUCT_VIV], "min_rate_padlock": [PRODUCT_LI, PRODUCT_VIV],
}
HISTORY_COLUMNS = ["Producto", "Usuario que hizo el cargue", "Fecha de cargue", "Valor cargado"]
NO_DATA_MESSAGE = "Sin información para el rango seleccionado"  # S117-4


# --- Banderas de supuestos "por confirmar" de la Ola 4 (unico lugar donde se encienden o apagan; se leen en cada llamada). ---
# Cada una indica el supuesto (S-code, Kora > supuestos_triage_sf216) que la origina; variables de entorno OLA4_* (ver .env.example).
def _flag(name, default):
    return env(name, default).strip().lower() in ("1", "true", "si", "yes", "on")


def s114_validate_catalogs():
    """S114-3 (POR CONFIRMAR: la tabla de la HU dice N/A): Segmento especial, Segmento y Destino contra catalogos."""
    return _flag("OLA4_S114_VALIDATE_CATALOGS", "1")


def s114_require_all_fields():
    """Sin supuesto propio: el molde tiene `skipEmptyCellsValidation`, es decir, por defecto se validan celdas vacias."""
    return _flag("OLA4_S114_REQUIRE_ALL_FIELDS", "1")


def s116_dup_ignore_case_and_spaces():
    """S116-1: el duplicado de Codigo no distingue mayusculas ni espacios."""
    return _flag("OLA4_S116_DUP_IGNORE_CASE_AND_SPACES", "1")


def s116_require_all_fields():
    """Sin supuesto propio (S116-3: se mantiene lo implementado): el molde valida celdas vacias por defecto."""
    return _flag("OLA4_S116_REQUIRE_ALL_FIELDS", "1")


def s117_enforce_role():
    """S117-3: solo el rol Administrador Pricing Personas descarga."""
    return _flag("OLA4_S117_ENFORCE_ROLE", "1")


def s117_allowed_role():
    return env("OLA4_S117_ALLOWED_ROLE", "Administrador Pricing Personas")


def s117_max_range_months():
    """S117-5 (POR CONFIRMAR): rango maximo en meses. 0 = sin limite."""
    return int(env("OLA4_S117_MAX_RANGE_MONTHS", "12"))


def s117_tz_offset_hours():
    """S117-2: hora de Colombia = UTC-5 (sin horario de verano)."""
    return int(env("OLA4_S117_TZ_OFFSET_HOURS", "-5"))
