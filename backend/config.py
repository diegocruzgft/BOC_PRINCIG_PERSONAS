"""Configuracion del tipo de parametro. Patron del molde: CONFIG_JSON_<TIPO> con VALID_COLUMNS (viene de variable de
entorno si existe) y VIEWS_BY_PARAM_TYPE. NO_DEFINIDO: nombre del tipo ('opex_vivienda'), D7."""
import json
import os

PARAM_TYPE = "opex_vivienda"
# --- TO_113 % disponibilidad de depositos actuales (valor unico con vista del ultimo cargue) ---
DEPOSITS_PARAM_TYPE = "currentDeposists_percentageAv"  # serviceType real segun molde_parametro_pricing (single-form, LI)
DEPOSITS_TABLE = "ADMMPP.TBL_PORC_DEPOSITOS_ACT_SANDBOX"  # sandbox; en el banco: TBL_PORCENTAJE_DEPOSITOS_ACT
DEPOSITS_VIEW = "ADMMPP_PR.VW_PORC_DEPOSITOS_ACT"          # vista sin TOP (nombre PROPUESTO); el repositorio toma el ultimo cargue
DEPOSITS_COLUMNS = (("NUM_ID_CARGUE", "id"), ("NUM_VALOR", "valor"),
                    ("STR_USUARIO_CARGUE", "usuario_cargue"), ("DTM_FECHA_CARGUE", "fecha_cargue"))
# Que se muestra si el parametro no tiene cargues (la HU no lo define; decision del sandbox, por confirmar con el negocio):
# no se inventa ningun valor; la API devuelve ultimo_cargue = null y este texto, y el front oculta fecha, usuario y valor.
DEPOSITS_NO_LOADS_MESSAGE = "Aun no hay cargues registrados para este parametro"

# --- TO_115 Segmento especial (tabla administrable). Nombres de serviceType PROPUESTOS (los reales no estan en Kora). ---
SPECIAL_SEGMENTS_PARAM_TYPE = "special_segments_admin"        # grilla de la tabla administrable
SPECIAL_SEGMENTS_CATALOG_TYPE = "special_segments_catalog"    # lista (select) alimentada por la misma tabla
SPECIAL_SEGMENTS_VIEW = "ADMMPP_PR.VW_ITEMS_SEGMENTOS_ESPECIALES"  # vista real nombrada en la HU; estructura aqui PROPUESTA
SPECIAL_SEGMENTS_COLUMNS = (("NUM_ID_SEGMENTO_ESPECIAL", "id"), ("STR_DESCRIPCION", "descripcion"))
SPECIAL_SEGMENTS_ORDER = ("descripcion", "id")               # criterio 2: Descripcion ASC (el Id solo desempata)
HIDDEN_GRID_FIELDS = {SPECIAL_SEGMENTS_PARAM_TYPE: ["id"]}   # criterio 1: el Id Segmento Especial no se muestra en la grilla
SPECIAL_SEGMENTS_SEED = ("Segmento Zeta (ficticio)", "alfa ficticio", "Álamo ficticio", "Beta ficticio", "segmento beta 2 (ficticio)",
                         "Gamma ficticio", "Épsilon ficticio", "delta ficticio")  # datos ficticios, sin orden a proposito

# --- MPP_002 (grilla del lado del servidor). Supuestos S002-1..S002-3: pendientes de validar con el negocio. ---
PAGE_SIZES = (10, 30, 50)       # MPP_002 criterio 1: paginacion de 10, 30 y 50 registros
DEFAULT_PAGE_SIZE = 10          # S002-1: tamano por defecto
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


def enforce_min_chars_server():
    """Interruptor unico de la validacion de FILTER_MIN_CHARS tambien en el servidor (por defecto apagado: S002-2 habla
    del comportamiento al escribir, es decir del front; el servidor acepta cualquier longitud). 1/true para encender."""
    return env("ENFORCE_FILTER_MIN_CHARS_SERVER", "0").lower() in ("1", "true", "yes")


def deposits_validate_range():
    """TO_113 dice que las validaciones actuales no cambian, pero NO se conocen. Para poder guardar un valor en el sandbox se usa
    la regla comun de porcentaje (0..100, 4 decimales) como SUSTITUTO; 0 la apaga. Reemplazar por la regla real del banco."""
    return env("DEPOSITS_VALIDATE_RANGE", "1").lower() in ("1", "true", "yes")
