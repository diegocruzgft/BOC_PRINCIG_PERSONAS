"""Caso de uso de consulta de la grilla de Cumplimiento RO Vivienda (Ajuste) (get-params). Solo lectura. Sin SQL.
Usa las mismas columnas que su caso de uso de cargue."""
from application.use_cases.get_home_loan_params_use_case import GetHomeLoanParamsUseCase
from application.use_cases.load_adjustment_compliance_target_profitability_home_loan_params_use_case import LoadAdjustmentComplianceTargetProfitabilityHomeLoanParamsUseCase


class GetAdjustmentComplianceTargetProfitabilityHomeLoanParamsUseCase(GetHomeLoanParamsUseCase):
    COLUMNS = LoadAdjustmentComplianceTargetProfitabilityHomeLoanParamsUseCase.COLUMNS
