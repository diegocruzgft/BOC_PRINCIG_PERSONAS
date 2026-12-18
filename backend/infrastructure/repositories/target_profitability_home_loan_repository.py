"""TargetProfitabilityHomeLoanRepository: acceso a datos del parametro RO Vivienda (VIV-021). Solo declara su entidad, sus objetos SQL y el mapeo explicito
columna fisica -> atributo; las sentencias son las de HomeLoanParamRepository (mismo patron SP_MERGE_VIV_<PARAM>).
Vista: config.VIEWS_BY_PARAM_TYPE['ro_vivienda']. SP por alinear con SP_MERGE_VIV_FACTOR_AJUSTE_FTP. ESCRITO Y NO EJECUTADO."""
from domain.entities.parameters_home_loan.target_profitability_home_loan import TargetProfitabilityHomeLoan
from infrastructure.repositories.home_loan_param_repository import HomeLoanParamRepository


class TargetProfitabilityHomeLoanRepository(HomeLoanParamRepository):
    PARAM_TYPE = "ro_vivienda"
    ENTITY = TargetProfitabilityHomeLoan
    AUDIT_TABLE = "ADMMPP.TBL_VIV_AUDITORIA_RENTAB_OBJ"
    SP_MERGE = "ADMMPP_PR.SP_MERGE_VIV_RENTAB_OBJ"
    SP_REJECT = "ADMMPP_PR.SP_MERGE_VIV_RECHAZ_RENTAB_OBJ"
    CATALOGS = ("destinos", "tipos_tasa", "clusters", "rangos_cluster")
    USES_PRODUCT = False
    # Mapeo explicito (columna fisica -> atributo del dominio), en el orden del SELECT
    _COLUMNS = (
        ("STR_SEGMENTO", "segmento"),
        ("STR_LINEA", "linea"),
        ("STR_DESTINO", "destino"),
        ("STR_TIPO_TASA", "tipo_tasa"),
        ("NUM_RANGO_SCORE_INFERIOR", "rango_score_inferior"),
        ("NUM_RANGO_MONTO_INFERIOR", "rango_monto_inferior"),
        ("NUM_RANGO_PLAZO_INFERIOR", "rango_plazo_inferior"),
        ("STR_CLUSTER", "cluster"),
        ("STR_RANGO_CLUSTER", "rango_cluster"),
        ("NUM_RENTABILIDAD_OBJETIVO", "rentabilidad_objetivo"),
        ("NUM_CUMPLIMIENTO_RO", "cumplimiento_ro"),
        ("DTM_FECHA_CARGUE", "fecha_cargue"),
        ("STR_USUARIO_CARGUE", "usuario_cargue"),
    )
    # Orden ascendente de la HU (la vista no lo garantiza: se aplica aqui)
    ORDER = ("segmento", "linea", "destino", "tipo_tasa", "rango_score_inferior", "rango_monto_inferior", "rango_plazo_inferior", "cluster", "rango_cluster")
    DESC_ATTRS = ()
