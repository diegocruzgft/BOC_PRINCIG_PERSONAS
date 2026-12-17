"""Definicion DECLARATIVA de cada parametro de cargue Excel (molde: "casi todo es configuracion declarativa").
Un ParamSpec describe columnas, llave, orden, filtros y objetos SQL de un tipo de parametro; el motor generico
(domain.py, caso de uso, repositorios, handlers, SQL generado) se arma desde aqui. Anadir un parametro = anadir un spec.

Tipos de columna (kind):
  catalog        texto validado contra un catalogo leido de la base (nunca listas fijas)
  int            entero en [lo, hi]
  pct            porcentaje guardado como FRACCION decimal (0.125 = 12,5 %), rango [lo, hi], 4 decimales (supuesto de la
                 Ola 2: "porcentajes como decimal con 4 decimales"; ver docs/SUPUESTOS_OLA2.md, pregunta Q-O2-1)
  pct_points     porcentaje en PUNTOS (12.5 = 12,5 %): solo el piloto VIV_018, que se conserva tal cual
  bool           Si / No
Las listas VALID_COLUMNS pueden sobreescribirse por variable de entorno CONFIG_JSON_<TIPO> (ver config.py).
"""
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Optional, Tuple

INT32_MAX = 2**31 - 1
INT64_MAX = 2**63 - 1

# Catalogos del sandbox: nombre interno -> (etiqueta en mensajes, tabla SQL de apoyo propuesta, datos FICTICIOS)
CATALOGS = {
    "segmentos": ("SEGMENTOS", "ADMMPP.SEGMENTOS", ["SEG_FICTICIO_A", "SEG_FICTICIO_B", "SEG_FICTICIO_C"]),            # TO_094
    "lineas": ("LINEAS_CREDITO", "ADMMPP.LINEAS_CREDITO", ["LINEA_FICTICIA_1", "LINEA_FICTICIA_2"]),                  # VIV_002
    "destinos": ("DESTINOS", "ADMMPP.DESTINOS", ["DESTINO_FICTICIO_1", "DESTINO_FICTICIO_2"]),                        # VIV_006
    "tipos_tasa": ("TIPO TASA", "ADMMPP.TIPOS_TASA", ["TASA_FICTICIA_FIJA", "TASA_FICTICIA_VARIABLE"]),               # VIV_003
    "clusters": ("CLUSTER", "ADMMPP.CLUSTERS", ["CLUSTER_FICTICIO_A", "CLUSTER_FICTICIO_B"]),                         # TO_098
    "rangos_cluster": ("RANGO_CLUSTER", "ADMMPP.RANGOS_CLUSTER", ["RANGO_FICTICIO_1", "RANGO_FICTICIO_2"]),           # TO_099
    "estados_garantia": ("ESTADO_GARANTIA", "ADMMPP.ESTADOS_GARANTIA", ["Nuevo", "Usada"]),                           # VIV_005
    "productos": ("PRODUCTOS", "ADMMPP.PRODUCTOS", ["VIVIENDA", "PRODUCTO_FICTICIO_A", "PRODUCTO_FICTICIO_B"]),       # TO_096
}
# producto -> plazos (VIV_012, tabla PRODUCTO_PLAZOS)
SEED_PLAZOS = {"VIVIENDA": [60, 120, 180, 240], "PRODUCTO_FICTICIO_A": [60, 120], "PRODUCTO_FICTICIO_B": [120, 240]}


@dataclass(frozen=True)
class Col:
    name: str                       # encabezado del Excel, tal cual la HU
    field: str                      # nombre interno (y columna SQL en mayusculas)
    kind: str
    label: str = None               # titulo visible de la grilla
    catalog: Optional[str] = None   # clave de CATALOGS (kind catalog)
    lo: Optional[Decimal] = None
    hi: Optional[Decimal] = None
    key: bool = False               # forma parte de la llave unica
    filter: bool = False            # filtro de la grilla
    plazo_de_producto: bool = False # el valor debe existir en PRODUCTO_PLAZOS del producto fijo (PRODUCTO_VIVIENDA)
    plazo_con: Optional[str] = None # campo Producto de la misma fila: el par (producto, plazo) debe existir
    round4: bool = False            # pct: redondear a 4 decimales en lugar de rechazar (solo si la HU lo dice)

    @property
    def title(self):
        return self.label or self.name.replace("_", " ")


@dataclass(frozen=True)
class ParamSpec:
    param_type: str                 # serviceType / ?paramType=
    hu: str
    title: str
    columns: Tuple[Col, ...]
    sort: Tuple[str, ...]           # campos, en orden de prioridad (todos ascendentes)
    editable: Tuple[str, ...] = ()  # campos editables a mano (vacio = solo Excel)
    sql: str = None                 # sufijo de objetos SQL: TBL_/VW_/SP_MERGE_/TBL_AUDITORIA_<sql>
    real_files: Tuple[str, ...] = ()  # archivos reales del banco que se tocarian (documentacion)
    supuestos: Tuple[str, ...] = ()

    def col(self, field_name):
        return next(c for c in self.columns if c.field == field_name)

    @property
    def key_fields(self):
        return tuple(c.field for c in self.columns if c.key)

    @property
    def filter_fields(self):
        return tuple(c.field for c in self.columns if c.filter)

    @property
    def value_fields(self):
        return tuple(c.field for c in self.columns if not c.key)

    @property
    def view(self):
        return "ADMMPP.VW_" + self.sql

    @property
    def table(self):
        return "ADMMPP.TBL_" + self.sql

    @property
    def audit_table(self):
        return "ADMMPP.TBL_AUDITORIA_" + self.sql

    @property
    def sp_merge(self):
        return "ADMMPP_PR.SP_MERGE_" + self.sql

    @property
    def sp_update(self):
        return "ADMMPP_PR.SP_ACTUALIZAR_" + self.sql

    @property
    def sp_reject(self):
        return "ADMMPP_PR.SP_AUDITAR_RECHAZO_" + self.sql

    @property
    def uses_fixed_producto(self):
        return any(c.plazo_de_producto for c in self.columns)


def D(x):
    return Decimal(str(x))


def _c(name, field_name, kind, **kw):
    return Col(name, field_name, kind, **kw)


FRAC = dict(lo=D(0), hi=D(1))            # 0 % a 100 %
FRAC_SIGNED = dict(lo=D(-1), hi=D(1))    # -100 % a 100 %

# --- VIV_018 (piloto, se conserva): OPEX Vivienda ---------------------------------------------------------------
OPEX_VIVIENDA = ParamSpec(
    param_type="opex_vivienda", hu="VIV_018", title="OPEX Vivienda", sql="OPEX_VIVIENDA",
    columns=(
        _c("Segmento", "segmento", "catalog", catalog="segmentos", key=True, filter=True),
        _c("Línea", "linea", "catalog", catalog="lineas", key=True, filter=True),
        _c("Rango_plazo_inferior", "rango_plazo_inferior", "int", lo=D(0), hi=D(INT32_MAX), key=True, filter=True,
           plazo_de_producto=True, label="Rango plazo inferior"),
        _c("Rango_monto_inferior", "rango_monto_inferior", "int", lo=D(0), hi=D(INT64_MAX), key=True, filter=True,
           label="Rango monto inferior"),
        _c("OPEX_EA", "opex_ea", "pct_points", lo=D(0), hi=D(100), label="OPEX EA (%)"),
    ),
    sort=("segmento", "linea", "rango_plazo_inferior", "rango_monto_inferior"),
)

# --- VIV_022: Cumplimiento RO Vivienda (Ajuste_Cumplimiento_RO); molde `actp` de Libre Inversion ----------------------
CUMPLIMIENTO_RO = ParamSpec(
    param_type="cumplimiento_ro_vivienda", hu="VIV_022", title="Cumplimiento RO Vivienda (Ajuste)", sql="CUMPLIMIENTO_RO_VIVIENDA",
    columns=(
        _c("Segmento", "segmento", "catalog", catalog="segmentos", key=True, filter=True),
        _c("Línea", "linea", "catalog", catalog="lineas", key=True, filter=True),
        _c("Destino", "destino", "catalog", catalog="destinos", key=True, filter=True),
        _c("Tipo tasa", "tipo_tasa", "catalog", catalog="tipos_tasa", key=True, filter=True),
        _c("Cluster", "cluster", "catalog", catalog="clusters", key=True, filter=True, label="Clúster"),
        _c("Rango_cluster", "rango_cluster", "catalog", catalog="rangos_cluster", key=True, filter=True, label="Rango clúster"),
        _c("Ajuste_Cumplimiento_RO", "ajuste_cumplimiento_ro", "pct", label="Ajuste Cumplimiento RO", **FRAC_SIGNED),
    ),
    sort=("segmento", "linea", "destino", "tipo_tasa", "cluster", "rango_cluster"),
    real_files=("CONFIG_JSON_ACTP (o CONFIG_JSON nuevo) y registro en param_types_registry.py", "load_*_use_case.py",
                "parameter-definitions.config.ts", "SP_MERGE_TASAS_AJU_CUMPLMNT_RO", "VW_TASAS_AJUSTE_CUMPLIMIENTO_RO"),
    supuestos=("S0", "Q-O2-1"),
)

# --- VIV_016: CoR por PI Vivienda; molde `corpi` de Libre Inversion. Solo lectura (CA7: sin editar ni eliminar a mano) ---------
COR_PI = ParamSpec(
    param_type="cor_pi_vivienda", hu="VIV_016", title="CoR por PI Vivienda", sql="COR_PI_VIVIENDA",
    columns=(
        _c("Segmento", "segmento", "catalog", catalog="segmentos", key=True, filter=True),
        _c("Línea", "linea", "catalog", catalog="lineas", key=True, filter=True),
        _c("Rango_monto_inferior", "rango_monto_inferior", "int", lo=D(0), hi=D(INT64_MAX), key=True, filter=True,
           label="Rango monto inferior"),
        _c("Rango_PI_inferior", "rango_pi_inferior", "pct", key=True, filter=True, label="Rango PI inferior", **FRAC),  # S016-3
        _c("Subrogación", "subrogacion", "bool", key=True, filter=True),
        _c("Estado_garantía", "estado_garantia", "catalog", catalog="estados_garantia", key=True, filter=True, label="Estado garantía"),
        _c("COR_PI_EA", "cor_pi_ea", "pct", label="CoR PI EA", **FRAC),  # S016-3: 4 decimales, decimal de 0 a 1
    ),
    # CA5: Segmento, Linea, Monto (numerico), PI (numerico), Subrogacion (de Si a No), Estado garantia (de Nuevo a Usada)
    sort=("segmento", "linea", "rango_monto_inferior", "rango_pi_inferior", "subrogacion", "estado_garantia"),
    real_files=("CONFIG_JSON_CORPI (o uno nuevo) y registro en param_types_registry.py", "load_*_use_case.py",
                "parameter-definitions.config.ts", "SP_MERGE_COSTOS_RIESGO_PI", "VW_COSTOS_RIESGO_PI"),
    supuestos=("S0", "S016-1", "S016-2", "S016-3", "Q-O2-1"),
)

# --- VIV_015: CoR por Score Vivienda; molde `cor` de Libre Inversion. Solo consulta -----------------------------------------
COR_SCORE = ParamSpec(
    param_type="cor_score_vivienda", hu="VIV_015", title="CoR por Score Vivienda", sql="COR_SCORE_VIVIENDA",
    columns=(
        _c("Segmento", "segmento", "catalog", catalog="segmentos", key=True, filter=True),
        _c("Línea", "linea", "catalog", catalog="lineas", key=True, filter=True),
        _c("Rango_plazo_inferior", "rango_plazo_inferior", "int", lo=D(0), hi=D(1000), key=True, filter=True,
           label="Rango plazo inferior"),  # HU: entero de 0 a 1000 (no se valida contra PRODUCTO_PLAZOS: la HU no lo pide)
        _c("Rango_monto_inferior", "rango_monto_inferior", "int", lo=D(0), hi=D(INT64_MAX), key=True, filter=True,
           label="Rango monto inferior"),
        _c("Rango_score_inferior", "rango_score_inferior", "int", lo=D(0), hi=D(1000), key=True, filter=True,
           label="Rango score inferior"),
        _c("Subrogación", "subrogacion", "bool", key=True, filter=True),
        _c("Estado_garantía", "estado_garantia", "catalog", catalog="estados_garantia", key=True, filter=True, label="Estado garantía"),
        _c("COR_Score_EA", "cor_score_ea", "pct", label="CoR Score EA", **FRAC),  # S015-2: efectiva anual, decimal de 0 a 1, 4 decimales
    ),
    # S015-1: orden de la TABLA de ordenamiento (no el de CA4): Segmento, Linea, Monto, Score, Subrogacion (Si -> No),
    # Estado garantia (Nuevo -> Usada); Rango_plazo_inferior va como ultimo criterio.
    sort=("segmento", "linea", "rango_monto_inferior", "rango_score_inferior", "subrogacion", "estado_garantia", "rango_plazo_inferior"),
    real_files=("CONFIG_JSON_COR (o uno nuevo) y registro en param_types_registry.py", "load_*_use_case.py",
                "parameter-definitions.config.ts", "SP_MERGE_COSTOS_RIESGO", "VW_COSTOS_RIESGO"),
    supuestos=("S0", "S015-1", "S015-2", "S015-3", "Q-O2-1"),
)

# --- VIV_019: Otros ingresos y egresos EA; molde `oie` de Libre Inversion. Solo lectura, misma llave y orden que VIV_018 ------
OTROS_ING_EGR = ParamSpec(
    param_type="otros_ing_egr_vivienda", hu="VIV_019", title="Otros ingresos y egresos Vivienda", sql="OTROS_ING_EGR_VIVIENDA",
    columns=(
        _c("Segmento", "segmento", "catalog", catalog="segmentos", key=True, filter=True),
        _c("Línea", "linea", "catalog", catalog="lineas", key=True, filter=True),
        _c("Rango_plazo_inferior", "rango_plazo_inferior", "int", lo=D(0), hi=D(INT32_MAX), key=True, filter=True,
           plazo_de_producto=True, label="Rango plazo inferior"),  # HU: «Producto/plazos (VIV_012)»; igual que VIV_018
        _c("Rango_monto_inferior", "rango_monto_inferior", "int", lo=D(0), hi=D(INT64_MAX), key=True, filter=True,
           label="Rango monto inferior"),
        # S019-3: se guarda con su signo (-100 % a 100 %, 4 decimales); ingreso o egreso lo interpreta el calculo, no el parametro.
        # round4: la HU dice «redondeo a 4 decimales» (unica HU que lo dice): se redondea en vez de rechazar los decimales sobrantes.
        _c("Otros_ingresos_y_egresos_EA", "otros_ingresos_egresos_ea", "pct", round4=True, label="Otros ingresos y egresos EA", **FRAC_SIGNED),
    ),
    sort=("segmento", "linea", "rango_plazo_inferior", "rango_monto_inferior"),
    real_files=("CONFIG_JSON_INCOME_EXPENSES (o uno nuevo) y registro en param_types_registry.py", "load_*_use_case.py",
                "parameter-definitions.config.ts", "SP_MERGE_TASAS_OTROS_ING_EGR_NAMV", "TBL_TASAS_OTROS_ING_EGR_NAMV"),
    supuestos=("S0", "S019-1", "S019-2", "S019-3", "Q-O2-1"),
)

# --- VIV_021: RO Vivienda (Rentabilidad_objetivo y Cumplimiento_RO); molde `tp` / `ctp` de Libre Inversion. Solo lectura ----
RO_VIVIENDA = ParamSpec(
    param_type="ro_vivienda", hu="VIV_021", title="RO Vivienda", sql="RO_VIVIENDA",
    columns=(
        _c("Segmento", "segmento", "catalog", catalog="segmentos", key=True, filter=True),
        _c("Línea", "linea", "catalog", catalog="lineas", key=True, filter=True),
        _c("Destino", "destino", "catalog", catalog="destinos", key=True, filter=True),
        _c("Tipo tasa", "tipo_tasa", "catalog", catalog="tipos_tasa", key=True, filter=True),
        _c("Rango_score_inferior", "rango_score_inferior", "int", lo=D(0), hi=D(1000), key=True, label="Rango score inferior"),
        _c("Rango_monto_inferior", "rango_monto_inferior", "int", lo=D(0), hi=D(INT64_MAX), key=True, label="Rango monto inferior"),
        _c("Rango_plazo_inferior", "rango_plazo_inferior", "int", lo=D(0), hi=D(1000), key=True, label="Rango plazo inferior"),
        _c("Clúster", "cluster", "catalog", catalog="clusters", key=True, filter=True, label="Clúster"),
        _c("Rango_cluster", "rango_cluster", "catalog", catalog="rangos_cluster", key=True, filter=True, label="Rango clúster"),
        _c("Rentabilidad_objetivo", "rentabilidad_objetivo", "pct", label="Rentabilidad objetivo", **FRAC_SIGNED),
        # S021-1: Cumplimiento_RO viaja con la RO (como `ctp` de LI); el ajuste es otro parametro (VIV_022).
        _c("Cumplimiento_RO", "cumplimiento_ro", "pct", label="Cumplimiento RO", **FRAC_SIGNED),
    ),
    # Orden de la HU: Segmento, Linea, Destino, Tipo tasa (alfabetico); Score, Monto, Plazo (numerico); Cluster, Rango (alfabetico)
    sort=("segmento", "linea", "destino", "tipo_tasa", "rango_score_inferior", "rango_monto_inferior", "rango_plazo_inferior",
          "cluster", "rango_cluster"),
    real_files=("CONFIG_JSON_TP y CONFIG_JSON_CTP (o uno nuevo) y registro en param_types_registry.py", "load_*_use_case.py",
                "parameter-definitions.config.ts", "SP_MERGE_TASAS_RENTABILIDAD_OBJ", "SP_OBTENER_RENTAB_OBJ"),
    supuestos=("S0", "S021-1", "S021-2", "S021-3", "Q-O2-1", "Q-O2-2"),
)

# --- VIV_014: Factor Ajuste FTP; molde `ftp` de Libre Inversion. Excel MAS edicion manual de registros existentes --------------
FACTOR_AJUSTE_FTP = ParamSpec(
    param_type="factor_ajuste_ftp_vivienda", hu="VIV_014", title="Factor Ajuste FTP Vivienda", sql="FACTOR_AJUSTE_FTP_VIVIENDA",
    columns=(
        _c("Producto", "producto", "catalog", catalog="productos", key=True, filter=True),          # PRODUCTOS (TO_096)
        _c("Tipo Tasa", "tipo_tasa", "catalog", catalog="tipos_tasa", key=True, filter=True),       # TIPO TASA (VIV_003)
        # Producto/plazos (VIV_012): el PAR (producto, plazo) debe existir en PRODUCTO_PLAZOS
        _c("Plazo", "plazo", "int", lo=D(0), hi=D(INT32_MAX), key=True, filter=True, plazo_con="producto"),
        _c("Factor Ajuste FTP", "factor_ajuste_ftp", "pct", label="Factor Ajuste FTP", **FRAC_SIGNED),  # -100 % a 100 %, acepta negativos
    ),
    sort=("producto", "tipo_tasa", "plazo"),  # CA4: Producto asc, Tipo Tasa asc, Plazo numerico asc
    # S014-2: la edicion manual solo ACTUALIZA el valor de registros existentes; no se crean ni eliminan a mano. La llave
    # identifica el registro y no se edita (pregunta abierta Q-014-1). S014-3: un nuevo Excel reemplaza todo, ediciones incluidas.
    editable=("factor_ajuste_ftp",),
    real_files=("CONFIG_JSON_FTP (molde) o uno nuevo y registro en param_types_registry.py", "load_*_use_case.py y un caso de uso "
                "de edicion (base_dto_crud_use_case) con su DTO y SP_CRUD_*", "parameter-definitions.config.ts (editButton)",
                "SP_MERGE_TASAS_FTP (molde)", "VW_TASAS_FTP (molde)"),
    supuestos=("S0", "S014-1", "S014-2", "S014-3", "Q-O2-1"),
)

SPECS = {s.param_type: s for s in (OPEX_VIVIENDA, CUMPLIMIENTO_RO, COR_PI, COR_SCORE, OTROS_ING_EGR, RO_VIVIENDA, FACTOR_AJUSTE_FTP)}
