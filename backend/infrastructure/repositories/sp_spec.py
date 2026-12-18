"""Descripcion del contrato de un SP_MERGE_VIV_* de cargue (patron de SP_MERGE_VIV_FACTOR_AJUSTE_FTP, 14 pasos): campos del JSON
de entrada, catalogos que mapea, reglas de rango y mensajes. La usan dos clientes que NO deben desalinearse:
  * in_memory_sp_merge.py (doble en memoria del SP, para pruebas y sandbox local) y
  * tools/generar_sql.py (SQL de los SP nuevos y de las replicas de sandbox de los SP reales).
Cada repositorio de parametro declara su SP_FIELDS (el contrato del SP que llama). Es el lado del SP: las reglas de la HU para
el Excel, la grilla y la edicion siguen en los casos de uso (COLUMNS); tests/test_sp_contract.py comprueba que ambos coinciden.
Sin SQL ni HTTP."""
from dataclasses import dataclass
from decimal import Decimal
from typing import Optional, Tuple

INT32_MAX = 2**31 - 1
INT64_MAX = 2**63 - 1

# ---- objetos de catalogo: nombre -> (tabla, columna de descripcion, columna de activo | None, existe en la BD real)
# Reales (se replican en sandbox con el MISMO nombre): TBL_PRODUCTOS (STR_DESCRIPCION), TBL_TIPO_TASA_GEN (STR_DSCRP_TIPO),
# TBL_VIV_ESTADOS_GARANTIAS. El resto son catalogos propios del sandbox (no hay DDL real en la referencia).
CATALOG_OBJECTS = {
    "productos": ("ADMMPP.TBL_PRODUCTOS", "STR_DESCRIPCION", None, True),
    "tipos_tasa": ("ADMMPP.TBL_TIPO_TASA_GEN", "STR_DSCRP_TIPO", None, True),
    "estados_garantia": ("ADMMPP.TBL_VIV_ESTADOS_GARANTIAS", "STR_DESCRIPCION", None, True),
    "segmentos": ("ADMMPP.TBL_SEGMENTOS", "STR_NOMBRE", "BLN_ACTIVO", False),
    "lineas": ("ADMMPP.TBL_VIV_LINEAS_CREDITO", "STR_NOMBRE", "BLN_ACTIVO", False),
    "destinos": ("ADMMPP.TBL_VIV_DESTINOS", "STR_NOMBRE", "BLN_ACTIVO", False),
    "clusters": ("ADMMPP.TBL_CLUSTERS", "STR_NOMBRE", "BLN_ACTIVO", False),
    "rangos_cluster": ("ADMMPP.TBL_RANGOS_CLUSTER", "STR_NOMBRE", "BLN_ACTIVO", False),
}
# Id de cada catalogo en su propia tabla (para replicas y vistas de sandbox)
CATALOG_ID = {"productos": "NUM_ID_PRODUCTO", "tipos_tasa": "NUM_ID_TIPO_TASA", "estados_garantia": "NUM_ID_ESTADO_GARANTIA",
              "segmentos": "NUM_ID_SEGMENTO", "lineas": "NUM_ID_LINEA", "destinos": "NUM_ID_DESTINO", "clusters": "NUM_ID_CLUSTER",
              "rangos_cluster": "NUM_ID_RANGO_CLUSTER"}
PRODUCT_TERMS = ("ADMMPP.TBL_PRODUCTO_PLAZOS", "NUM_ID_PRODUCTO", "NUM_PLAZO")  # NUM_PLAZO concatenado con ';' (real)
# Paso 7: catalogos "principales"; paso 8: el resto (el SP real: 7 productos, 8 tipos de tasa)
STEP7 = ("productos", "segmentos", "lineas", "destinos")
# Mensaje de no encontrados por catalogo (paso 7/8), igual que el del SP real para productos
NOT_FOUND = {"productos": "Los siguientes productos no se encuentran parametrizados: ",
             "segmentos": "Los siguientes segmentos no se encuentran parametrizados: ",
             "lineas": "Las siguientes líneas de crédito no se encuentran parametrizadas: ",
             "destinos": "Los siguientes destinos no se encuentran parametrizados: ",
             "tipos_tasa": "Los siguientes tipos de tasa no se encuentran parametrizados: ",
             "clusters": "Los siguientes clústeres no se encuentran parametrizados: ",
             "rangos_cluster": "Los siguientes rangos de clúster no se encuentran parametrizados: ",
             "estados_garantia": "Los siguientes estados de garantía no se encuentran parametrizados: "}

MSG_JSON = "El contenido recibido no corresponde a un JSON válido."
MSG_EMPTY = "No se encontraron registros para procesar."
MSG_PLAZOS = "Existen plazos que no están parametrizados para el producto: "
MSG_DUP = "El registro que intenta cargar ya existe para la llave "          # S0 v2 (SP nuevos y VIV_015)
MSG_DUP_PRODUCTO = "El registro que intenta cargar ya existe para el producto "  # SP real de VIV_014
MSG_PI_FILE = "El archivo contiene registros duplicados por Segmento, Línea, Rango monto, Rango PI, Subrogación y Estado garantía."  # SP real VIV_016
MSG_PI_TABLE = "Uno o más registros ya existen para la llave funcional definida."                                                       # SP real VIV_016


@dataclass(frozen=True)
class SpField:
    attr: str                     # atributo de la entidad (mismo nombre en API y dominio)
    kind: str                     # catalog | int | pct | bool
    tcol: str                     # columna de la tabla: la del ID para un catalogo (p. ej. NUM_ID_PRODUCTOS_TIPO_CREDITO = la Linea)
    label: str                    # nombre del campo en los mensajes
    catalog: Optional[str] = None
    lo: Optional[Decimal] = None
    hi: Optional[Decimal] = None
    key: bool = False             # forma parte de la llave funcional
    plazo_con: Optional[str] = None   # atributo del producto de la misma fila: el par (producto, plazo) debe existir (VIV_014)
    plazo_fijo: bool = False          # el plazo debe existir en los plazos del producto fijo (VIV_019, backend agrega Producto)
    round4: bool = False              # pct: el SP redondea a 4 decimales en lugar de rechazar
    key_label: Optional[str] = None   # etiqueta en el mensaje de llave si difiere de label (VIV_015, SP real)
    range_message: Optional[str] = None  # mensaje de rango del SP real si difiere del generico

    @property
    def json(self):
        """Propiedad JSON en PascalCase: rango_plazo_inferior -> RangoPlazoInferior"""
        return "".join(p.capitalize() for p in self.attr.split("_"))

    @property
    def stg(self):
        """Columna del staging #src / #src_mapped"""
        if self.kind == "catalog":
            return "STR_" + self.attr.upper()
        return self.tcol

    @property
    def is_plazo(self):
        return bool(self.plazo_con or self.plazo_fijo)

    @property
    def klabel(self):
        return self.key_label or self.label


def Cat(attr, catalog, tcol, label, **kw):
    return SpField(attr, "catalog", tcol, label, catalog=catalog, **kw)


def Int(attr, tcol, label, lo=0, hi=INT32_MAX, **kw):
    return SpField(attr, "int", tcol, label, lo=Decimal(lo), hi=Decimal(hi), **kw)


def Pct(attr, tcol, label, lo, hi, **kw):
    return SpField(attr, "pct", tcol, label, lo=Decimal(lo), hi=Decimal(hi), **kw)


def Bool(attr, tcol, label, **kw):
    return SpField(attr, "bool", tcol, label, **kw)


@dataclass(frozen=True)
class SpSpec:
    param_type: str
    hu: str
    sp: str                       # ADMMPP_PR.SP_MERGE_VIV_<PARAM>
    table: str                    # tabla (ADMMPP.TBL_VIV_<PARAM>)
    fields: Tuple[SpField, ...]
    real: bool                    # True = el SP YA existe en la BD real (no se modifica; el doble y la replica de sandbox solo lo reflejan)
    dup_style: str = "s0v2"       # s0v2 | producto (VIV_014) | pi (VIV_016)
    check_decimals: bool = True   # el SP nuevo rechaza mas de 4 decimales (el SP real no lo documenta)
    uses_product: bool = False    # el backend agrega Producto a cada item (el Excel no lo trae) para validar el plazo

    @property
    def keys(self):
        return [f for f in self.fields if f.key]

    @property
    def product_field(self):
        """Campo producto de la fila (VIV_014) o None"""
        return next((f for f in self.fields if f.catalog == "productos"), None)

    @property
    def has_plazo_check(self):
        return any(f.is_plazo for f in self.fields)

    def catalog_fields(self, step):
        """Campos de catalogo de los pasos 7 (principales) u 8 (resto), en el orden de la HU"""
        return [f for f in self.fields if f.kind == "catalog" and (f.catalog in STEP7) == (step == 7)]


def _hint(f):
    return {"int": " (entero)", "pct": " (número o porcentaje)", "bool": " (Sí o No)", "catalog": ""}[f.kind]


def required_message(spec):
    """Paso 4: nombra los campos a validar. Ej.: 'Verifique los campos obligatorios y sus tipos: Segmento, Línea y OPEX EA (número o porcentaje).'"""
    parts = []
    for f in spec.fields:
        extra = " (entero mayor a 0)" if f.is_plazo else _hint(f)
        parts.append(f.label + extra)
    head = ", ".join(parts[:-1]) + " y " + parts[-1] if len(parts) > 1 else parts[0]
    return "Verifique los campos obligatorios y sus tipos: %s." % head


def _pct_text(d):
    return format((d * 100).normalize(), "f") + "%"


class RangeRule:
    """Regla del paso 5: sql(col) -> condicion de violacion en T-SQL; violated(v) -> lo mismo en Python; message."""
    def __init__(self, attr, kind, lo, hi, message, decimals=False):
        self.attr, self.kind, self.lo, self.hi, self.message, self.decimals = attr, kind, lo, hi, message, decimals

    def sql(self, col):
        if self.decimals:
            return "ROUND(%s, 4) <> %s" % (col, col)
        if self.hi is None:
            return "%s < %s" % (col, self.lo)
        return "%s < %s OR %s > %s" % (col, self.lo, col, self.hi)

    def violated(self, v):
        if self.decimals:
            return v.quantize(Decimal("1e-4")) != v
        return v < self.lo or (self.hi is not None and v > self.hi)


def range_rules(spec):
    rules = []
    for f in spec.fields:
        if f.kind == "int":
            if f.hi < INT32_MAX:
                rules.append(RangeRule(f.attr, "int", f.lo, f.hi, f.range_message or "El campo %s debe estar entre %s y %s." % (f.label, f.lo, f.hi)))
            else:
                rules.append(RangeRule(f.attr, "int", f.lo, None, f.range_message or "El campo %s debe ser mayor o igual a %s." % (f.label, f.lo)))
        elif f.kind == "pct":
            rules.append(RangeRule(f.attr, "pct", f.lo, f.hi, f.range_message or "El campo %s debe estar entre %s y %s." % (f.label, _pct_text(f.lo), _pct_text(f.hi))))
            if spec.check_decimals and not f.round4:  # la fraccion admite 4 decimales (HU); la columna es DECIMAL(9,6)
                rules.append(RangeRule(f.attr, "pct", None, None, "El campo %s admite máximo 4 decimales." % f.label, decimals=True))
    return rules


def plazos_message(pairs):
    return MSG_PLAZOS + ", ".join("%s - plazo %s" % p for p in pairs)


def key_text(spec, values):
    """Mensaje de duplicado. values: dict attr -> valor ya canonico (catalogos por descripcion, bool Si/No)."""
    if spec.dup_style == "producto":
        return MSG_DUP_PRODUCTO + str(values[spec.product_field.attr])
    return MSG_DUP + ", ".join("%s=%s" % (f.klabel, values[f.attr]) for f in spec.keys)


def dup_file_message(spec, values):
    return MSG_PI_FILE if spec.dup_style == "pi" else key_text(spec, values)


def dup_table_message(spec, values):
    return MSG_PI_TABLE if spec.dup_style == "pi" else key_text(spec, values)
