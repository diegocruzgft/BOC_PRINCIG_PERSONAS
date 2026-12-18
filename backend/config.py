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
# TABLAS ADMINISTRABLES (CRUD en pantalla, sin cargue Excel): TO_100, VIV_023. Una entrada por tabla en ADMIN_PARAMETERS.
# BANDERAS (un solo lugar): todo lo "por confirmar" o interpretado se enciende/apaga aqui o por variable de entorno
# (ADMIN_FLAG_<NOMBRE>=1|0). Cada bandera cita su supuesto (S-code del triage SF-216).
from dataclasses import dataclass  # noqa: E402


def _flag(name, default):
    raw = os.environ.get("ADMIN_FLAG_" + name)
    return default if raw is None else raw.strip().lower() in ("1", "true", "si", "yes")


FLAGS = {
    # Interpretacion de "sin distinguir mayusculas ni espacios" (S0/S023-4/S100): True (lectura literal, por defecto) =
    # se ignoran TODOS los espacios (ABC DE == ABCDE); False = solo se recortan los extremos y se colapsan los espacios
    # internos repetidos. PENDIENTE de confirmar con el negocio.
    "DUP_IGNORE_ALL_SPACES": _flag("DUP_IGNORE_ALL_SPACES", True),
    # TO_100 CA "busqueda por Descripcion sensible a la escritura": se interpreta como filtro mientras se escribe,
    # «contiene» sin distinguir mayusculas (igual que el piloto, D17). True = distinguir mayusculas.
    "SEARCH_CASE_SENSITIVE": _flag("SEARCH_CASE_SENSITIVE", False),
    # S100-2: bloquear la eliminacion de un estamento usado en las tablas de aprobacion.
    "ESTAMENTO_BLOCK_DELETE_IF_IN_USE": _flag("ESTAMENTO_BLOCK_DELETE_IF_IN_USE", True),
    # S023-3 (POR CONFIRMAR con el negocio): el catalogo que consume VIV_024 (catalog_father) ofrece solo seguros Activos
    # para crear nuevas categorias; los Tipo Seguro ya creados de un seguro Inactivo se conservan. False = ofrecer todos.
    "SEGURO_CATALOG_ONLY_ACTIVE": _flag("SEGURO_CATALOG_ONLY_ACTIVE", True),
}


@dataclass(frozen=True)
class AdminParameterSpec:
    """Parte de NEGOCIO de una tabla administrable (lo que usa el caso de uso). Lo de acceso a datos (vista, SP, columnas)
    vive en el repositorio de cada entidad."""
    key: str                      # serviceType / ?table= (NO_DEFINIDO: nombre real a confirmar contra el codigo del banco)
    hu: str
    title: str
    max_desc: int
    dup_message: str              # {desc} = descripcion digitada
    has_estado: bool = False
    deletable: bool = True
    block_delete_if_in_use: bool = False   # regla de negocio (S100-2): se evalua en DeleteEntityParamUseCase
    in_use_message: str = ""
    products: tuple = ("LIBRE_INVERSION",)


ADMIN_PARAMETERS = {}  # table key -> AdminParameterSpec (una entrada por HU)

# TO_100. S0: se mantiene el texto literal de la HU solo para Descripcion repetida. S100-2: bloqueo de eliminacion si esta en
# uso. S100-4: producto Libre Inversion. Tabla general (sin modulo).
ADMIN_PARAMETERS["estamentos"] = AdminParameterSpec(
    key="estamentos", hu="TO_100", title="Estamentos", max_desc=100,
    dup_message="el registro que se intenta crear ya se encuentra incluido dentro del parámetro",
    deletable=True, block_delete_if_in_use=True, in_use_message="No se puede eliminar: el estamento está en uso",
    products=("LIBRE_INVERSION",),
)

# VIV_023. S023-1/S023-2: CRUD en pantalla sin cargue Excel y sin borrado fisico (se inactiva con Estado). S023-4: mensaje S0.
ADMIN_PARAMETERS["seguros_vivienda"] = AdminParameterSpec(
    key="seguros_vivienda", hu="VIV_023", title="Seguros Vivienda", max_desc=60,
    dup_message="El registro que intenta cargar ya existe para la llave {desc}",
    has_estado=True, deletable=False, products=("VIVIENDA",),
)
