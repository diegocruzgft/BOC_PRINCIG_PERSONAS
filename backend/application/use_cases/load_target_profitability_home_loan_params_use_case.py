"""Caso de uso de cargue masivo de RO Vivienda (VIV-021). Real: target_profitability.py + compliance_target_profitability.py / targetProfitability_repository.py + complianceTargetProfitability_repository.py / load_targetProfitability_params_use_case.py (no disponibles); moldes `tp` y `ctp` de Libre Inversion (SP_MERGE_TASAS_RENTABILIDAD_OBJ).
Aqui viven las reglas de negocio de la HU (columnas, tipos, rangos, llave, catalogos); el flujo comun esta en
LoadHomeLoanParamsUseCase y el repositorio solo accede a datos. Sin SQL."""
from application.use_cases.home_loan_param_column import D, INT32_MAX, INT64_MAX, HomeLoanParamColumn as Col  # noqa: F401
from application.use_cases.load_home_loan_params_use_case import LoadHomeLoanParamsUseCase
from domain.entities.parameters_home_loan.target_profitability_home_loan import TargetProfitabilityHomeLoan

FRAC = dict(lo=D(0), hi=D(1))            # 0 % a 100 %
FRAC_SIGNED = dict(lo=D(-1), hi=D(1))    # -100 % a 100 %


class LoadTargetProfitabilityHomeLoanParamsUseCase(LoadHomeLoanParamsUseCase):
    PARAM_TYPE = "ro_vivienda"
    HU = "VIV_021"
    TITLE = "RO Vivienda"
    ENTITY = TargetProfitabilityHomeLoan
    COLUMNS = (
        Col("Segmento", "segmento", "catalog", catalog="segmentos", key=True, filter=True),
        Col("Línea", "linea", "catalog", catalog="lineas", key=True, filter=True),
        Col("Destino", "destino", "catalog", catalog="destinos", key=True, filter=True),
        Col("Tipo tasa", "tipo_tasa", "catalog", catalog="tipos_tasa", key=True, filter=True),
        Col("Rango_score_inferior", "rango_score_inferior", "int", lo=D(0), hi=D(1000), key=True, label="Rango score inferior"),
        Col("Rango_monto_inferior", "rango_monto_inferior", "int", lo=D(0), hi=D(INT64_MAX), key=True, label="Rango monto inferior"),
        Col("Rango_plazo_inferior", "rango_plazo_inferior", "int", lo=D(0), hi=D(1000), key=True, label="Rango plazo inferior"),
        Col("Clúster", "cluster", "catalog", catalog="clusters", key=True, filter=True, label="Clúster"),
        Col("Rango_cluster", "rango_cluster", "catalog", catalog="rangos_cluster", key=True, filter=True, label="Rango clúster"),
        Col("Rentabilidad_objetivo", "rentabilidad_objetivo", "pct", label="Rentabilidad objetivo", **FRAC_SIGNED),
        # S021-1: Cumplimiento_RO viaja con la RO (como `ctp` de LI); el ajuste es otro parametro (VIV_022).
        Col("Cumplimiento_RO", "cumplimiento_ro", "pct", label="Cumplimiento RO", **FRAC_SIGNED),
    )
