"""Caso de uso de consulta de la grilla de Factor Ajuste FTP Vivienda (get-params). Solo lectura. Sin SQL.
Usa las mismas columnas que su caso de uso de cargue."""
from application.use_cases.get_home_loan_params_use_case import GetHomeLoanParamsUseCase
from application.use_cases.load_ftp_rate_home_loan_params_use_case import LoadFtpRateHomeLoanParamsUseCase


class GetFtpRateHomeLoanParamsUseCase(GetHomeLoanParamsUseCase):
    COLUMNS = LoadFtpRateHomeLoanParamsUseCase.COLUMNS
