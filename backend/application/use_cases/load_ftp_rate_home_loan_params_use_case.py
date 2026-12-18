"""Caso de uso de cargue masivo de Factor Ajuste FTP Vivienda (VIV-014). Real: ftp_rate.py / ftp_rate_repository.py / load_ftp_params_use_case.py (no disponibles); molde `ftp` de Libre Inversion (SP_MERGE_TASAS_FTP).
Aqui viven las reglas de negocio de la HU (columnas, tipos, rangos, llave, catalogos); el flujo comun esta en
LoadHomeLoanParamsUseCase y el repositorio solo accede a datos. Sin SQL."""
from application.use_cases.home_loan_param_column import D, INT32_MAX, INT64_MAX, HomeLoanParamColumn as Col  # noqa: F401
from application.use_cases.load_home_loan_params_use_case import LoadHomeLoanParamsUseCase
from domain.entities.parameters_home_loan.ftp_rate_home_loan import FtpRateHomeLoan

FRAC = dict(lo=D(0), hi=D(1))            # 0 % a 100 %
FRAC_SIGNED = dict(lo=D(-1), hi=D(1))    # -100 % a 100 %


class LoadFtpRateHomeLoanParamsUseCase(LoadHomeLoanParamsUseCase):
    PARAM_TYPE = "factor_ajuste_ftp_vivienda"
    HU = "VIV_014"
    TITLE = "Factor Ajuste FTP Vivienda"
    ENTITY = FtpRateHomeLoan
    COLUMNS = (
        Col("Producto", "producto", "catalog", catalog="productos", key=True, filter=True),          # PRODUCTOS (TO_096)
        Col("Tipo Tasa", "tipo_tasa", "catalog", catalog="tipos_tasa", key=True, filter=True),       # TIPO TASA (VIV_003)
        # Producto/plazos (VIV_012): el PAR (producto, plazo) debe existir en los plazos de ese producto
        Col("Plazo", "plazo", "int", lo=D(0), hi=D(INT32_MAX), key=True, filter=True, plazo_con="producto"),
        Col("Factor Ajuste FTP", "factor_ajuste_ftp", "pct", label="Factor Ajuste FTP", **FRAC_SIGNED),  # -100 % a 100 %, acepta negativos
    )
