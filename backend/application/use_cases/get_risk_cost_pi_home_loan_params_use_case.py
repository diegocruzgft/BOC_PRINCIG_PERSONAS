"""Caso de uso de consulta de la grilla de CoR por PI Vivienda (get-params). Solo lectura. Sin SQL.
Usa las mismas columnas que su caso de uso de cargue."""
from application.use_cases.get_home_loan_params_use_case import GetHomeLoanParamsUseCase
from application.use_cases.load_risk_cost_pi_home_loan_params_use_case import LoadRiskCostPiHomeLoanParamsUseCase


class GetRiskCostPiHomeLoanParamsUseCase(GetHomeLoanParamsUseCase):
    COLUMNS = LoadRiskCostPiHomeLoanParamsUseCase.COLUMNS
