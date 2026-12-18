"""Caso de uso de consulta de la grilla de RO Vivienda (get-params). Solo lectura. Sin SQL.
Usa las mismas columnas que su caso de uso de cargue."""
from application.use_cases.get_home_loan_params_use_case import GetHomeLoanParamsUseCase
from application.use_cases.load_target_profitability_home_loan_params_use_case import LoadTargetProfitabilityHomeLoanParamsUseCase


class GetTargetProfitabilityHomeLoanParamsUseCase(GetHomeLoanParamsUseCase):
    COLUMNS = LoadTargetProfitabilityHomeLoanParamsUseCase.COLUMNS
