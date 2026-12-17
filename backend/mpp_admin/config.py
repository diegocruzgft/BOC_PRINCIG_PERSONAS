"""Configuracion de las TABLAS ADMINISTRABLES (CRUD en pantalla, sin cargue Excel). Patron del molde: tabla
administrable en administration/config + SP_CRUD_* + catalogo. Una entrada por tabla en TABLES.

BANDERAS (un solo lugar): todo lo "por confirmar" o interpretado se enciende/apaga aqui o por variable de entorno
(ADMIN_FLAG_<NOMBRE>=1|0). Cada bandera cita su supuesto (S-code del triage SF-216)."""
import os
from dataclasses import dataclass, field

PAGE_SIZE = 10  # HU: 10 registros por pagina


def _flag(name, default):
    raw = os.environ.get("ADMIN_FLAG_" + name)
    return default if raw is None else raw.strip().lower() in ("1", "true", "si", "yes")


FLAGS = {
    # Interpretacion de "sin distinguir mayusculas ni espacios" (S0/S023-4/S100): True (lectura literal, por defecto) =
    # se ignoran TODOS los espacios (ABC DE == ABCDE, igual que el SP_CRUD_* del sandbox); False = solo se recortan los
    # extremos y se colapsan los espacios internos repetidos. PENDIENTE de confirmar con el negocio.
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
class TableSpec:
    key: str                      # serviceType / ?table= (NO_DEFINIDO: nombre real a confirmar contra el codigo del banco)
    hu: str
    title: str
    view: str                     # vista de la grilla
    sp: str                       # procedimiento CRUD
    max_desc: int
    dup_message: str              # {desc} = descripcion digitada
    has_estado: bool = False
    deletable: bool = True
    in_use_message: str = ""
    usage_tables: tuple = field(default_factory=tuple)  # tablas donde se revisa uso antes de eliminar
    products: tuple = ("LIBRE_INVERSION",)


# S0 para TO_100: se mantiene el texto literal de la HU, solo para Descripcion repetida (HU TO_100, S0).
ESTAMENTOS = TableSpec(
    key="estamentos", hu="TO_100", title="Estamentos", view="ADMMPP.VW_ESTAMENTOS", sp="ADMMPP_PR.SP_CRUD_ESTAMENTOS",
    max_desc=100,
    dup_message="el registro que se intenta crear ya se encuentra incluido dentro del parámetro",
    deletable=True, in_use_message="No se puede eliminar: el estamento está en uso",
    usage_tables=("TBL_APROB_ESTABLECIMIENTO", "TBL_APROB_ESTAMENTO_ESPECIALES"),  # S100-2
    products=("LIBRE_INVERSION",),  # S100-4
)

# S023-1/S023-2: CRUD en pantalla sin cargue Excel y sin borrado fisico (se inactiva con Estado). S023-4: mensaje S0.
SEGUROS_VIVIENDA = TableSpec(
    key="seguros_vivienda", hu="VIV_023", title="Seguros Vivienda", view="ADMMPP.VW_SEGUROS_VIVIENDA",
    sp="ADMMPP_PR.SP_CRUD_SEGUROS_VIVIENDA", max_desc=60,
    dup_message="El registro que intenta cargar ya existe para la llave {desc}",
    has_estado=True, deletable=False, products=("VIVIENDA",),
)

TABLES = {ESTAMENTOS.key: ESTAMENTOS, SEGUROS_VIVIENDA.key: SEGUROS_VIVIENDA}

# Columna que referencia al estamento en las tablas de aprobacion: NO_DEFINIDO (DDL real no disponible). Se asume el
# mismo nombre del campo (ID_ESTAMENTOS) solo en las tablas ficticias del sandbox.
USAGE_COLUMN = "ID_ESTAMENTOS"


def env(name, default=None):
    return os.environ.get(name, default)
