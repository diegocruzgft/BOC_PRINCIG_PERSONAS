"""Caso de uso de cargue masivo de OPEX Vivienda (VIV-018). Real: opex.py / opex_repository.py / load_opex_params_use_case.py (no disponibles).
Aqui viven las reglas de negocio de la HU (columnas, tipos, rangos, llave, catalogos); el flujo comun esta en
LoadHomeLoanParamsUseCase y el repositorio solo accede a datos. Sin SQL."""
from application.use_cases.home_loan_param_column import D, INT32_MAX, INT64_MAX, HomeLoanParamColumn as Col  # noqa: F401
from application.use_cases.load_home_loan_params_use_case import LoadHomeLoanParamsUseCase
from domain.entities.parameters_home_loan.opex_home_loan import OpexHomeLoan


class LoadOpexHomeLoanParamsUseCase(LoadHomeLoanParamsUseCase):
    PARAM_TYPE = "opex_vivienda"
    HU = "VIV_018"
    TITLE = "OPEX Vivienda"
    ENTITY = OpexHomeLoan
    COLUMNS = (
        Col("Segmento", "segmento", "catalog", catalog="segmentos", key=True, filter=True),
        Col("Línea", "linea", "catalog", catalog="lineas", key=True, filter=True),
        Col("Rango_plazo_inferior", "rango_plazo_inferior", "int", lo=D(0), hi=D(INT32_MAX), key=True, filter=True,
            plazo_de_producto=True, label="Rango plazo inferior"),
        Col("Rango_monto_inferior", "rango_monto_inferior", "int", lo=D(0), hi=D(INT64_MAX), key=True, filter=True,
            label="Rango monto inferior"),
        Col("OPEX_EA", "opex_ea", "pct_points", lo=D(0), hi=D(100), label="OPEX EA (%)"),
    )
