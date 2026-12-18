"""Caso de uso de edicion manual de un registro existente de Factor Ajuste FTP Vivienda (CA6, S014-2). Solo se edita el valor; la llave no.
Las reglas son las de su cargue (mismas columnas). Sin SQL."""
from application.use_cases.load_ftp_rate_home_loan_params_use_case import LoadFtpRateHomeLoanParamsUseCase
from application.use_cases.update_home_loan_param_use_case import UpdateHomeLoanParamUseCase


class UpdateFtpRateHomeLoanParamUseCase(UpdateHomeLoanParamUseCase):
    COLUMNS = LoadFtpRateHomeLoanParamsUseCase.COLUMNS
    EDITABLE = ("factor_ajuste_ftp",)
