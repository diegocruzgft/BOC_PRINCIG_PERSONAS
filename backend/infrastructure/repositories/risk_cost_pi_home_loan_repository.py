"""RiskCostPiHomeLoanRepository: acceso a datos del parametro CoR por PI Vivienda (VIV-016). Los objetos YA EXISTEN en la BD real
(TBL_VIV_COSTO_RIESGO_PI, VW_VIV_COSTO_RIESGO_PI, SP_MERGE_VIV_COSTO_RIESGO_PI): el repositorio los usa tal cual y no crea ni modifica nada.
Columnas reales de la tabla (referencia): NUM_ID_COSTO_RIESGO_PI, NUM_ID_SEGMENTO, NUM_ID_PRODUCTOS_TIPO_CREDITO (la Linea),
NUM_RANGO_MONTO_INFERIOR decimal(18,2), NUM_RANGO_PI_INFERIOR decimal(9,6), BLN_SUBROGACION, NUM_ID_ESTADO_GARANTIA,
NUM_COSTO_RIESGO_PI_EA decimal(9,6), STR_USUARIO_CREACION, DTM_FECHA_CREACION.
SUPUESTO (confirmar contra la BD real): los nombres de las columnas de la VISTA no estan en la referencia; se asume el estilo de la
vista de VIV_014 (camelCase). Estan solo en _COLUMNS. Duplicados del SP real: en el archivo 'El archivo contiene registros duplicados
por Segmento, Línea, Rango monto, Rango PI, Subrogación y Estado garantía.'; contra la tabla 'Uno o más registros ya existen para la
llave funcional definida.' ESCRITO Y NO EJECUTADO."""
from domain.entities.parameters_home_loan.risk_cost_pi_home_loan import RiskCostPiHomeLoan
from infrastructure.repositories.home_loan_param_repository import HomeLoanParamRepository
from infrastructure.repositories.sp_spec import INT64_MAX, Bool, Cat, Int, Pct, SpSpec


class RiskCostPiHomeLoanRepository(HomeLoanParamRepository):
    PARAM_TYPE = "cor_pi_vivienda"
    ENTITY = RiskCostPiHomeLoan
    TABLE = "ADMMPP.TBL_VIV_COSTO_RIESGO_PI"
    AUDIT_TABLE = "ADMMPP.TBL_VIV_AUDITORIA_CARGUES"   # SOLO SANDBOX, compartida (la auditoria real es TBL_CONFIG_AUDITORIA_PARAMETROS, DDL desconocido)
    AUDIT_PARAM = "cor_pi_vivienda"
    SP_MERGE = "ADMMPP_PR.SP_MERGE_VIV_COSTO_RIESGO_PI"   # SP real, no se modifica
    SP_REJECT = None
    SP_SPEC = SpSpec(
        param_type=PARAM_TYPE, hu="VIV_016", sp=SP_MERGE, table=TABLE, real=True, dup_style="pi", check_decimals=False,
        fields=(
            Cat("segmento", "segmentos", "NUM_ID_SEGMENTO", "Segmento", key=True),
            Cat("linea", "lineas", "NUM_ID_PRODUCTOS_TIPO_CREDITO", "Línea", key=True),
            Int("rango_monto_inferior", "NUM_RANGO_MONTO_INFERIOR", "Rango monto inferior", hi=INT64_MAX, key=True),
            Pct("rango_pi_inferior", "NUM_RANGO_PI_INFERIOR", "Rango PI inferior", 0, 1, key=True),
            Bool("subrogacion", "BLN_SUBROGACION", "Subrogación", key=True),
            Cat("estado_garantia", "estados_garantia", "NUM_ID_ESTADO_GARANTIA", "Estado garantía", key=True),
            Pct("cor_pi_ea", "NUM_COSTO_RIESGO_PI_EA", "CoR PI EA", 0, 1),
        ))
    # Mapeo explicito (columna de la vista -> atributo del dominio), en el orden del SELECT. SUPUESTO de nombres (ver cabecera).
    _COLUMNS = (
        ("strSegmento", "segmento"),
        ("strLinea", "linea"),
        ("numRangoMontoInferior", "rango_monto_inferior"),
        ("numRangoPiInferior", "rango_pi_inferior"),
        ("blnSubrogacion", "subrogacion"),
        ("strEstadoGarantia", "estado_garantia"),
        ("numCostoRiesgoPiEa", "cor_pi_ea"),
    )
    # Orden ascendente de la HU (la vista no lo garantiza: se aplica aqui)
    ORDER = ("segmento", "linea", "rango_monto_inferior", "rango_pi_inferior", "subrogacion", "estado_garantia")
    DESC_ATTRS = ("subrogacion",)
