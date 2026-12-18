"""Caso de uso de cargue masivo de Cumplimiento RO Vivienda (Ajuste) (VIV-022). Real: adjustment_compliance_target_profitability.py / adjustmentComplianceTargetProfitability_repository.py (no disponibles); molde `actp` de Libre Inversion (SP_MERGE_TASAS_AJU_CUMPLMNT_RO).
Aqui viven las reglas de negocio de la HU (columnas, tipos, rangos, llave, catalogos); el flujo comun esta en
LoadHomeLoanParamsUseCase y el repositorio solo accede a datos. Sin SQL."""
from application.use_cases.home_loan_param_column import D, INT32_MAX, INT64_MAX, HomeLoanParamColumn as Col  # noqa: F401
from application.use_cases.load_home_loan_params_use_case import LoadHomeLoanParamsUseCase
from domain.entities.parameters_home_loan.adjustment_compliance_target_profitability_home_loan import AdjustmentComplianceTargetProfitabilityHomeLoan

FRAC = dict(lo=D(0), hi=D(1))            # 0 % a 100 %
FRAC_SIGNED = dict(lo=D(-1), hi=D(1))    # -100 % a 100 %


class LoadAdjustmentComplianceTargetProfitabilityHomeLoanParamsUseCase(LoadHomeLoanParamsUseCase):
    PARAM_TYPE = "cumplimiento_ro_vivienda"
    HU = "VIV_022"
    TITLE = "Cumplimiento RO Vivienda (Ajuste)"
    ENTITY = AdjustmentComplianceTargetProfitabilityHomeLoan
    COLUMNS = (
        Col("Segmento", "segmento", "catalog", catalog="segmentos", key=True, filter=True),
        Col("Línea", "linea", "catalog", catalog="lineas", key=True, filter=True),
        Col("Destino", "destino", "catalog", catalog="destinos", key=True, filter=True),
        Col("Tipo tasa", "tipo_tasa", "catalog", catalog="tipos_tasa", key=True, filter=True),
        Col("Cluster", "cluster", "catalog", catalog="clusters", key=True, filter=True, label="Clúster"),
        Col("Rango_cluster", "rango_cluster", "catalog", catalog="rangos_cluster", key=True, filter=True, label="Rango clúster"),
        Col("Ajuste_Cumplimiento_RO", "ajuste_cumplimiento_ro", "pct", label="Ajuste Cumplimiento RO", **FRAC_SIGNED),
    )
