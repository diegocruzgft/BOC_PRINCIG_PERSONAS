"""Caso de uso de cargue masivo de CoR por Score Vivienda (VIV-015). Real: risk_cost.py / cor_repository.py / load_cor_params_use_case.py (no disponibles); molde `cor` de Libre Inversion (SP_MERGE_COSTOS_RIESGO).
Aqui viven las reglas de negocio de la HU (columnas, tipos, rangos, llave, catalogos); el flujo comun esta en
LoadHomeLoanParamsUseCase y el repositorio solo accede a datos. Sin SQL."""
from application.use_cases.home_loan_param_column import D, INT32_MAX, INT64_MAX, HomeLoanParamColumn as Col  # noqa: F401
from application.use_cases.load_home_loan_params_use_case import LoadHomeLoanParamsUseCase
from domain.entities.parameters_home_loan.risk_cost_home_loan import RiskCostHomeLoan

FRAC = dict(lo=D(0), hi=D(1))            # 0 % a 100 %
FRAC_SIGNED = dict(lo=D(-1), hi=D(1))    # -100 % a 100 %


class LoadRiskCostHomeLoanParamsUseCase(LoadHomeLoanParamsUseCase):
    PARAM_TYPE = "cor_score_vivienda"
    HU = "VIV_015"
    TITLE = "CoR por Score Vivienda"
    ENTITY = RiskCostHomeLoan
    COLUMNS = (
        Col("Segmento", "segmento", "catalog", catalog="segmentos", key=True, filter=True),
        Col("Línea", "linea", "catalog", catalog="lineas", key=True, filter=True),
        Col("Rango_plazo_inferior", "rango_plazo_inferior", "int", lo=D(0), hi=D(1000), key=True, filter=True,
            label="Rango plazo inferior"),  # HU: entero de 0 a 1000 (no se valida contra los plazos del producto: la HU no lo pide)
        Col("Rango_monto_inferior", "rango_monto_inferior", "int", lo=D(0), hi=D(INT64_MAX), key=True, filter=True,
            label="Rango monto inferior"),
        Col("Rango_score_inferior", "rango_score_inferior", "int", lo=D(0), hi=D(1000), key=True, filter=True,
            label="Rango score inferior"),
        Col("Subrogación", "subrogacion", "bool", key=True, filter=True),
        Col("Estado_garantía", "estado_garantia", "catalog", catalog="estados_garantia", key=True, filter=True, label="Estado garantía"),
        Col("COR_Score_EA", "cor_score_ea", "pct", label="CoR Score EA", **FRAC),  # S015-2: efectiva anual, decimal de 0 a 1, 4 decimales
    )
