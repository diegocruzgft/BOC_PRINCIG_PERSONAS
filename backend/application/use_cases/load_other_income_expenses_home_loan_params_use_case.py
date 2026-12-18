"""Caso de uso de cargue masivo de Otros ingresos y egresos Vivienda (VIV-019). Real: other_income_expenses.py / other_income_expense_repository.py / load_other_income_expense_use_case.py (no disponibles); molde `oie` de Libre Inversion (TBL_TASAS_OTROS_ING_EGR_NAMV).
Aqui viven las reglas de negocio de la HU (columnas, tipos, rangos, llave, catalogos); el flujo comun esta en
LoadHomeLoanParamsUseCase y el repositorio solo accede a datos. Sin SQL."""
from application.use_cases.home_loan_param_column import D, INT32_MAX, INT64_MAX, HomeLoanParamColumn as Col  # noqa: F401
from application.use_cases.load_home_loan_params_use_case import LoadHomeLoanParamsUseCase
from domain.entities.parameters_home_loan.other_income_expenses_home_loan import OtherIncomeExpensesHomeLoan

FRAC = dict(lo=D(0), hi=D(1))            # 0 % a 100 %
FRAC_SIGNED = dict(lo=D(-1), hi=D(1))    # -100 % a 100 %


class LoadOtherIncomeExpensesHomeLoanParamsUseCase(LoadHomeLoanParamsUseCase):
    PARAM_TYPE = "otros_ing_egr_vivienda"
    HU = "VIV_019"
    TITLE = "Otros ingresos y egresos Vivienda"
    ENTITY = OtherIncomeExpensesHomeLoan
    COLUMNS = (
        Col("Segmento", "segmento", "catalog", catalog="segmentos", key=True, filter=True),
        Col("Línea", "linea", "catalog", catalog="lineas", key=True, filter=True),
        Col("Rango_plazo_inferior", "rango_plazo_inferior", "int", lo=D(0), hi=D(INT32_MAX), key=True, filter=True,
            plazo_de_producto=True, label="Rango plazo inferior"),  # HU: «Producto/plazos (VIV_012)»; igual que VIV_018
        Col("Rango_monto_inferior", "rango_monto_inferior", "int", lo=D(0), hi=D(INT64_MAX), key=True, filter=True,
            label="Rango monto inferior"),
        # S019-3: se guarda con su signo (-100 % a 100 %, 4 decimales); ingreso o egreso lo interpreta el calculo, no el parametro.
        # round4: la HU dice «redondeo a 4 decimales» (unica HU que lo dice): se redondea en vez de rechazar los decimales sobrantes.
        Col("Otros_ingresos_y_egresos_EA", "otros_ingresos_egresos_ea", "pct", round4=True, label="Otros ingresos y egresos EA", **FRAC_SIGNED),
    )
