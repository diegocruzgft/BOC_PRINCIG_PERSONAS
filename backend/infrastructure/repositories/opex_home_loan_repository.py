"""OpexHomeLoanRepository: acceso a datos del parametro OPEX Vivienda (VIV-018). Solo declara su entidad, sus objetos SQL y el mapeo explicito
columna fisica -> atributo; las sentencias son las de HomeLoanParamRepository (mismo patron SP_MERGE_VIV_<PARAM>).
Vista: config.VIEWS_BY_PARAM_TYPE['opex_vivienda']. SP por alinear con SP_MERGE_VIV_FACTOR_AJUSTE_FTP. ESCRITO Y NO EJECUTADO."""
from domain.entities.parameters_home_loan.opex_home_loan import OpexHomeLoan
from infrastructure.repositories.home_loan_param_repository import HomeLoanParamRepository


class OpexHomeLoanRepository(HomeLoanParamRepository):
    PARAM_TYPE = "opex_vivienda"
    ENTITY = OpexHomeLoan
    AUDIT_TABLE = "ADMMPP.TBL_VIV_AUDITORIA_TASAS_OPEX"
    SP_MERGE = "ADMMPP_PR.SP_MERGE_VIV_TASAS_OPEX"
    SP_REJECT = "ADMMPP_PR.SP_MERGE_VIV_RECHAZ_TASAS_OPEX"
    CATALOGS = ()
    USES_PRODUCT = True
    # Mapeo explicito (columna fisica -> atributo del dominio), en el orden del SELECT
    _COLUMNS = (
        ("STR_SEGMENTO", "segmento"),
        ("STR_LINEA", "linea"),
        ("NUM_RANGO_PLAZO_INFERIOR", "rango_plazo_inferior"),
        ("NUM_RANGO_MONTO_INFERIOR", "rango_monto_inferior"),
        ("NUM_OPEX_EA", "opex_ea"),
        ("DTM_FECHA_CARGUE", "fecha_cargue"),
        ("STR_USUARIO_CARGUE", "usuario_cargue"),
    )
    # Orden ascendente de la HU (la vista no lo garantiza: se aplica aqui)
    ORDER = ("segmento", "linea", "rango_plazo_inferior", "rango_monto_inferior")
    DESC_ATTRS = ()
