"""Caso de uso de consulta de la grilla de CoR por Score Vivienda (get-params). Solo lectura. Sin SQL.
Usa las mismas columnas que su caso de uso de cargue."""
from application.use_cases.get_home_loan_params_use_case import GetHomeLoanParamsUseCase
from application.use_cases.load_risk_cost_home_loan_params_use_case import LoadRiskCostHomeLoanParamsUseCase


class GetRiskCostHomeLoanParamsUseCase(GetHomeLoanParamsUseCase):
    COLUMNS = LoadRiskCostHomeLoanParamsUseCase.COLUMNS
