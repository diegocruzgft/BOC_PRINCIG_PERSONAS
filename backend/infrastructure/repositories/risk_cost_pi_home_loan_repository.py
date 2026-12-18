"""RiskCostPiHomeLoanRepository: acceso a datos del parametro CoR por PI Vivienda (VIV-016). Solo declara su entidad, sus objetos SQL y el mapeo explicito
columna fisica -> atributo; las sentencias son las de HomeLoanParamRepository (mismo patron SP_MERGE_VIV_<PARAM>).
Vista: config.VIEWS_BY_PARAM_TYPE['cor_pi_vivienda']. SP por alinear con SP_MERGE_VIV_FACTOR_AJUSTE_FTP. ESCRITO Y NO EJECUTADO."""
from domain.entities.parameters_home_loan.risk_cost_pi_home_loan import RiskCostPiHomeLoan
from infrastructure.repositories.home_loan_param_repository import HomeLoanParamRepository


class RiskCostPiHomeLoanRepository(HomeLoanParamRepository):
    PARAM_TYPE = "cor_pi_vivienda"
    ENTITY = RiskCostPiHomeLoan
    AUDIT_TABLE = "ADMMPP.TBL_VIV_AUDITORIA_COR_PI"
    SP_MERGE = "ADMMPP_PR.SP_MERGE_VIV_COR_PI"
    SP_REJECT = "ADMMPP_PR.SP_MERGE_VIV_RECHAZ_COR_PI"
    CATALOGS = ("estados_garantia",)
    USES_PRODUCT = False
    # Mapeo explicito (columna fisica -> atributo del dominio), en el orden del SELECT
    _COLUMNS = (
        ("STR_SEGMENTO", "segmento"),
        ("STR_LINEA", "linea"),
        ("NUM_RANGO_MONTO_INFERIOR", "rango_monto_inferior"),
        ("NUM_RANGO_PI_INFERIOR", "rango_pi_inferior"),
        ("BLN_SUBROGACION", "subrogacion"),
        ("STR_ESTADO_GARANTIA", "estado_garantia"),
        ("NUM_COR_PI_EA", "cor_pi_ea"),
        ("DTM_FECHA_CARGUE", "fecha_cargue"),
        ("STR_USUARIO_CARGUE", "usuario_cargue"),
    )
    # Orden ascendente de la HU (la vista no lo garantiza: se aplica aqui)
    ORDER = ("segmento", "linea", "rango_monto_inferior", "rango_pi_inferior", "subrogacion", "estado_garantia")
    DESC_ATTRS = ("subrogacion",)
