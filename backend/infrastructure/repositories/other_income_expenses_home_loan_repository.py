"""OtherIncomeExpensesHomeLoanRepository: acceso a datos del parametro Otros ingresos y egresos Vivienda (VIV-019). Solo declara su entidad, sus objetos SQL, el contrato del SP de cargue (SP_SPEC) y el
mapeo explicito columna de la vista -> atributo; las sentencias son las de HomeLoanParamRepository. El SP_MERGE_VIV_<PARAM> es NUEVO
y sigue el patron de SP_MERGE_VIV_FACTOR_AJUSTE_FTP (14 pasos, @items_json/@truncate, salida ok/message; mensaje de duplicado S0 v2).
No audita: la auditoria la escribe el repositorio. Vista: config.VIEWS_BY_PARAM_TYPE. ESCRITO Y NO EJECUTADO."""
from domain.entities.parameters_home_loan.other_income_expenses_home_loan import OtherIncomeExpensesHomeLoan
from infrastructure.repositories.home_loan_param_repository import HomeLoanParamRepository
from infrastructure.repositories.sp_spec import INT64_MAX, Cat, Int, Pct, SpSpec


class OtherIncomeExpensesHomeLoanRepository(HomeLoanParamRepository):
    PARAM_TYPE = "otros_ing_egr_vivienda"
    ENTITY = OtherIncomeExpensesHomeLoan
    TABLE = "ADMMPP.TBL_VIV_OTROS_ING_EGR"
    AUDIT_TABLE = "ADMMPP.TBL_VIV_AUD_OTROS_ING_EGR"
    SP_MERGE = "ADMMPP_PR.SP_MERGE_VIV_OTROS_ING_EGR"
    SP_REJECT = None
    # Contrato del SP. Producto no es columna del Excel: el backend lo agrega a cada item (PRODUCTO_VIVIENDA) para validar el plazo (paso 9).
    SP_SPEC = SpSpec(
        param_type=PARAM_TYPE, hu="VIV_019", sp=SP_MERGE, table=TABLE, real=False, uses_product=True,
        fields=(
            Cat("segmento", "segmentos", "NUM_ID_SEGMENTO", "Segmento", key=True),
            Cat("linea", "lineas", "NUM_ID_PRODUCTOS_TIPO_CREDITO", "Línea", key=True),
            Int("rango_plazo_inferior", "NUM_RANGO_PLAZO_INFERIOR", "Rango plazo inferior", key=True, plazo_fijo=True),
            Int("rango_monto_inferior", "NUM_RANGO_MONTO_INFERIOR", "Rango monto inferior", hi=INT64_MAX, key=True),
            Pct("otros_ingresos_egresos_ea", "NUM_OTROS_INGRESOS_EGRESOS_EA", "Otros ingresos y egresos EA", -1, 1, round4=True),
        ))
    # Mapeo explicito (columna de la vista -> atributo del dominio), en el orden del SELECT
    _COLUMNS = (
        ("STR_SEGMENTO", "segmento"),
        ("STR_LINEA", "linea"),
        ("NUM_RANGO_PLAZO_INFERIOR", "rango_plazo_inferior"),
        ("NUM_RANGO_MONTO_INFERIOR", "rango_monto_inferior"),
        ("NUM_OTROS_INGRESOS_EGRESOS_EA", "otros_ingresos_egresos_ea"),
        ("DTM_FECHA_CREACION", "fecha_cargue"),
        ("STR_USUARIO_CREACION", "usuario_cargue"),
    )
    # Orden ascendente de la HU (la vista no lo garantiza: se aplica aqui)
    ORDER = ("segmento", "linea", "rango_plazo_inferior", "rango_monto_inferior")
    DESC_ATTRS = ()
