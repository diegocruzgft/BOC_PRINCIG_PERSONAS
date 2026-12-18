"""Caso de uso de cargue masivo de CoR por PI Vivienda (VIV-016). Real: risk_cost_pi.py / corpi_repository.py (no disponibles); molde `corpi` de Libre Inversion (SP_MERGE_COSTOS_RIESGO_PI).
Aqui viven las reglas de negocio de la HU (columnas, tipos, rangos, llave, catalogos); el flujo comun esta en
LoadHomeLoanParamsUseCase y el repositorio solo accede a datos. Sin SQL."""
from application.use_cases.home_loan_param_column import D, INT32_MAX, INT64_MAX, HomeLoanParamColumn as Col  # noqa: F401
from application.use_cases.load_home_loan_params_use_case import LoadHomeLoanParamsUseCase
from domain.entities.parameters_home_loan.risk_cost_pi_home_loan import RiskCostPiHomeLoan

FRAC = dict(lo=D(0), hi=D(1))            # 0 % a 100 %
FRAC_SIGNED = dict(lo=D(-1), hi=D(1))    # -100 % a 100 %


class LoadRiskCostPiHomeLoanParamsUseCase(LoadHomeLoanParamsUseCase):
    PARAM_TYPE = "cor_pi_vivienda"
    HU = "VIV_016"
    TITLE = "CoR por PI Vivienda"
    ENTITY = RiskCostPiHomeLoan
    COLUMNS = (
        Col("Segmento", "segmento", "catalog", catalog="segmentos", key=True, filter=True),
        Col("Línea", "linea", "catalog", catalog="lineas", key=True, filter=True),
        Col("Rango_monto_inferior", "rango_monto_inferior", "int", lo=D(0), hi=D(INT64_MAX), key=True, filter=True,
            label="Rango monto inferior"),
        Col("Rango_PI_inferior", "rango_pi_inferior", "pct", key=True, filter=True, label="Rango PI inferior", **FRAC),  # S016-3
        Col("Subrogación", "subrogacion", "bool", key=True, filter=True),
        Col("Estado_garantía", "estado_garantia", "catalog", catalog="estados_garantia", key=True, filter=True, label="Estado garantía"),
        Col("COR_PI_EA", "cor_pi_ea", "pct", label="CoR PI EA", **FRAC),  # S016-3: 4 decimales, decimal de 0 a 1
    )
