"""AdjustmentComplianceTargetProfitabilityHomeLoanRepository: acceso a datos del parametro Cumplimiento RO Vivienda (Ajuste) (VIV-022). Solo declara su entidad, sus objetos SQL y el mapeo explicito
columna fisica -> atributo; las sentencias son las de HomeLoanParamRepository (mismo patron SP_MERGE_VIV_<PARAM>).
Vista: config.VIEWS_BY_PARAM_TYPE['cumplimiento_ro_vivienda']. SP por alinear con SP_MERGE_VIV_FACTOR_AJUSTE_FTP. ESCRITO Y NO EJECUTADO."""
from domain.entities.parameters_home_loan.adjustment_compliance_target_profitability_home_loan import AdjustmentComplianceTargetProfitabilityHomeLoan
from infrastructure.repositories.home_loan_param_repository import HomeLoanParamRepository


class AdjustmentComplianceTargetProfitabilityHomeLoanRepository(HomeLoanParamRepository):
    PARAM_TYPE = "cumplimiento_ro_vivienda"
    ENTITY = AdjustmentComplianceTargetProfitabilityHomeLoan
    AUDIT_TABLE = "ADMMPP.TBL_VIV_AUD_AJU_CUMPLMNT_RO"
    SP_MERGE = "ADMMPP_PR.SP_MERGE_VIV_AJU_CUMPLMNT_RO"
    SP_REJECT = "ADMMPP_PR.SP_RCHZ_VIV_AJU_CUMPLMNT_RO"
    CATALOGS = ("destinos", "tipos_tasa", "clusters", "rangos_cluster")
    USES_PRODUCT = False
    # Mapeo explicito (columna fisica -> atributo del dominio), en el orden del SELECT
    _COLUMNS = (
        ("STR_SEGMENTO", "segmento"),
        ("STR_LINEA", "linea"),
        ("STR_DESTINO", "destino"),
        ("STR_TIPO_TASA", "tipo_tasa"),
        ("STR_CLUSTER", "cluster"),
        ("STR_RANGO_CLUSTER", "rango_cluster"),
        ("NUM_AJUSTE_CUMPLIMIENTO_RO", "ajuste_cumplimiento_ro"),
        ("DTM_FECHA_CARGUE", "fecha_cargue"),
        ("STR_USUARIO_CARGUE", "usuario_cargue"),
    )
    # Orden ascendente de la HU (la vista no lo garantiza: se aplica aqui)
    ORDER = ("segmento", "linea", "destino", "tipo_tasa", "cluster", "rango_cluster")
    DESC_ATTRS = ()
