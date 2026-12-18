"""Caso de uso de consulta de la grilla de Otros ingresos y egresos Vivienda (get-params). Solo lectura. Sin SQL.
Usa las mismas columnas que su caso de uso de cargue."""
from application.use_cases.get_home_loan_params_use_case import GetHomeLoanParamsUseCase
from application.use_cases.load_other_income_expenses_home_loan_params_use_case import LoadOtherIncomeExpensesHomeLoanParamsUseCase


class GetOtherIncomeExpensesHomeLoanParamsUseCase(GetHomeLoanParamsUseCase):
    COLUMNS = LoadOtherIncomeExpensesHomeLoanParamsUseCase.COLUMNS
