"""AdjustmentComplianceTargetProfitabilityHomeLoanRepository: acceso a datos del parametro Cumplimiento RO Vivienda (Ajuste) (VIV-022). Solo declara su entidad, sus objetos SQL, el contrato del SP de cargue (SP_SPEC) y el
mapeo explicito columna de la vista -> atributo; las sentencias son las de HomeLoanParamRepository. El SP_MERGE_VIV_<PARAM> es NUEVO
y sigue el patron de SP_MERGE_VIV_FACTOR_AJUSTE_FTP (14 pasos, @items_json/@truncate, salida ok/message; mensaje de duplicado S0 v2).
No audita: la auditoria la escribe el repositorio. Vista: config.VIEWS_BY_PARAM_TYPE. ESCRITO Y NO EJECUTADO."""
from domain.entities.parameters_home_loan.adjustment_compliance_target_profitability_home_loan import AdjustmentComplianceTargetProfitabilityHomeLoan
from infrastructure.repositories.home_loan_param_repository import HomeLoanParamRepository
from infrastructure.repositories.sp_spec import Cat, Pct, SpSpec


class AdjustmentComplianceTargetProfitabilityHomeLoanRepository(HomeLoanParamRepository):
    PARAM_TYPE = "cumplimiento_ro_vivienda"
    ENTITY = AdjustmentComplianceTargetProfitabilityHomeLoan
    TABLE = "ADMMPP.TBL_VIV_AJU_CUMPLMNT_RO"
    AUDIT_TABLE = "ADMMPP.TBL_VIV_AUD_AJU_CUMPLMNT_RO"
    SP_MERGE = "ADMMPP_PR.SP_MERGE_VIV_AJU_CUMPLMNT_RO"
    SP_REJECT = None
    SP_SPEC = SpSpec(
        param_type=PARAM_TYPE, hu="VIV_022", sp=SP_MERGE, table=TABLE, real=False,
        fields=(
            Cat("segmento", "segmentos", "NUM_ID_SEGMENTO", "Segmento", key=True),
            Cat("linea", "lineas", "NUM_ID_PRODUCTOS_TIPO_CREDITO", "Línea", key=True),
            Cat("destino", "destinos", "NUM_ID_DESTINO", "Destino", key=True),
            Cat("tipo_tasa", "tipos_tasa", "NUM_ID_TIPO_TASA", "Tipo tasa", key=True),
            Cat("cluster", "clusters", "NUM_ID_CLUSTER", "Clúster", key=True),
            Cat("rango_cluster", "rangos_cluster", "NUM_ID_RANGO_CLUSTER", "Rango clúster", key=True),
            Pct("ajuste_cumplimiento_ro", "NUM_AJUSTE_CUMPLIMIENTO_RO", "Ajuste Cumplimiento RO", -1, 1),
        ))
    # Mapeo explicito (columna de la vista -> atributo del dominio), en el orden del SELECT
    _COLUMNS = (
        ("STR_SEGMENTO", "segmento"),
        ("STR_LINEA", "linea"),
        ("STR_DESTINO", "destino"),
        ("STR_TIPO_TASA", "tipo_tasa"),
        ("STR_CLUSTER", "cluster"),
        ("STR_RANGO_CLUSTER", "rango_cluster"),
        ("NUM_AJUSTE_CUMPLIMIENTO_RO", "ajuste_cumplimiento_ro"),
        ("DTM_FECHA_CREACION", "fecha_cargue"),
        ("STR_USUARIO_CREACION", "usuario_cargue"),
    )
    # Orden ascendente de la HU (la vista no lo garantiza: se aplica aqui)
    ORDER = ("segmento", "linea", "destino", "tipo_tasa", "cluster", "rango_cluster")
    DESC_ATTRS = ()
