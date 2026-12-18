"""OtherIncomeExpensesHomeLoanRepository: acceso a datos del parametro Otros ingresos y egresos Vivienda (VIV-019). Solo declara su entidad, sus objetos SQL y el mapeo explicito
columna fisica -> atributo; las sentencias son las de HomeLoanParamRepository (mismo patron SP_MERGE_VIV_<PARAM>).
Vista: config.VIEWS_BY_PARAM_TYPE['otros_ing_egr_vivienda']. SP por alinear con SP_MERGE_VIV_FACTOR_AJUSTE_FTP. ESCRITO Y NO EJECUTADO."""
from domain.entities.parameters_home_loan.other_income_expenses_home_loan import OtherIncomeExpensesHomeLoan
from infrastructure.repositories.home_loan_param_repository import HomeLoanParamRepository


class OtherIncomeExpensesHomeLoanRepository(HomeLoanParamRepository):
    PARAM_TYPE = "otros_ing_egr_vivienda"
    ENTITY = OtherIncomeExpensesHomeLoan
    AUDIT_TABLE = "ADMMPP.TBL_VIV_AUD_OTROS_ING_EGR"
    SP_MERGE = "ADMMPP_PR.SP_MERGE_VIV_OTROS_ING_EGR"
    SP_REJECT = "ADMMPP_PR.SP_RCHZ_VIV_OTROS_ING_EGR"
    CATALOGS = ()
    USES_PRODUCT = True
    # Mapeo explicito (columna fisica -> atributo del dominio), en el orden del SELECT
    _COLUMNS = (
        ("STR_SEGMENTO", "segmento"),
        ("STR_LINEA", "linea"),
        ("NUM_RANGO_PLAZO_INFERIOR", "rango_plazo_inferior"),
        ("NUM_RANGO_MONTO_INFERIOR", "rango_monto_inferior"),
        ("NUM_OTROS_INGRESOS_EGRESOS_EA", "otros_ingresos_egresos_ea"),
        ("DTM_FECHA_CARGUE", "fecha_cargue"),
        ("STR_USUARIO_CARGUE", "usuario_cargue"),
    )
    # Orden ascendente de la HU (la vista no lo garantiza: se aplica aqui)
    ORDER = ("segmento", "linea", "rango_plazo_inferior", "rango_monto_inferior")
    DESC_ATTRS = ()
