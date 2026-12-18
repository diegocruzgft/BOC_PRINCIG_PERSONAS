"""RiskCostHomeLoanRepository: acceso a datos del parametro CoR por Score Vivienda (VIV-015). Los objetos YA EXISTEN en la BD real
(TBL_VIV_COSTO_RIESGO, VW_VIV_COSTO_RIESGO, SP_MERGE_VIV_COSTO_RIESGO): el repositorio los usa tal cual y no crea ni modifica nada.
Columnas reales de la tabla (referencia): NUM_ID_COSTO_RIESGO, NUM_ID_SEGMENTO, NUM_ID_PRODUCTOS_TIPO_CREDITO (la Linea),
NUM_RANGO_PLAZO_INFERIOR, NUM_RANGO_MONTO_INFERIOR decimal(18,2), NUM_RANGO_SCORE_INFERIOR, BLN_SUBROGACION, NUM_ID_ESTADO_GARANTIA,
NUM_COSTO_RIESGO_EA decimal(9,6), STR_USUARIO_CREACION, DTM_FECHA_CREACION.
SUPUESTO (confirmar contra la BD real): los nombres de las columnas de la VISTA no estan en la referencia; se asume el estilo de la
vista de VIV_014 (camelCase). Estan solo en _COLUMNS. Duplicado: SP real con formato S0 v2 (Segmento=..., Línea=..., Plazo=...,
Monto=..., Score=..., Subrogación=..., Estado=...). ESCRITO Y NO EJECUTADO."""
from domain.entities.parameters_home_loan.risk_cost_home_loan import RiskCostHomeLoan
from infrastructure.repositories.home_loan_param_repository import HomeLoanParamRepository
from infrastructure.repositories.sp_spec import INT64_MAX, Bool, Cat, Int, Pct, SpSpec


class RiskCostHomeLoanRepository(HomeLoanParamRepository):
    PARAM_TYPE = "cor_score_vivienda"
    ENTITY = RiskCostHomeLoan
    TABLE = "ADMMPP.TBL_VIV_COSTO_RIESGO"
    AUDIT_TABLE = "ADMMPP.TBL_VIV_AUDITORIA_CARGUES"   # SOLO SANDBOX, compartida (la auditoria real es TBL_CONFIG_AUDITORIA_PARAMETROS, DDL desconocido)
    AUDIT_PARAM = "cor_score_vivienda"
    SP_MERGE = "ADMMPP_PR.SP_MERGE_VIV_COSTO_RIESGO"   # SP real, no se modifica
    SP_REJECT = None
    SP_SPEC = SpSpec(
        param_type=PARAM_TYPE, hu="VIV_015", sp=SP_MERGE, table=TABLE, real=True, dup_style="s0v2", check_decimals=False,
        fields=(
            Cat("segmento", "segmentos", "NUM_ID_SEGMENTO", "Segmento", key=True),
            Cat("linea", "lineas", "NUM_ID_PRODUCTOS_TIPO_CREDITO", "Línea", key=True),
            Int("rango_plazo_inferior", "NUM_RANGO_PLAZO_INFERIOR", "Rango plazo inferior", hi=1000, key=True, key_label="Plazo"),
            Int("rango_monto_inferior", "NUM_RANGO_MONTO_INFERIOR", "Rango monto inferior", hi=INT64_MAX, key=True, key_label="Monto"),
            Int("rango_score_inferior", "NUM_RANGO_SCORE_INFERIOR", "Rango score inferior", hi=1000, key=True, key_label="Score"),
            Bool("subrogacion", "BLN_SUBROGACION", "Subrogación", key=True),
            Cat("estado_garantia", "estados_garantia", "NUM_ID_ESTADO_GARANTIA", "Estado garantía", key=True, key_label="Estado"),
            Pct("cor_score_ea", "NUM_COSTO_RIESGO_EA", "CoR Score EA", 0, 1),
        ))
    # Mapeo explicito (columna de la vista -> atributo del dominio), en el orden del SELECT. SUPUESTO de nombres (ver cabecera).
    _COLUMNS = (
        ("strSegmento", "segmento"),
        ("strLinea", "linea"),
        ("numRangoPlazoInferior", "rango_plazo_inferior"),
        ("numRangoMontoInferior", "rango_monto_inferior"),
        ("numRangoScoreInferior", "rango_score_inferior"),
        ("blnSubrogacion", "subrogacion"),
        ("strEstadoGarantia", "estado_garantia"),
        ("numCostoRiesgoEa", "cor_score_ea"),
    )
    # Orden ascendente de la HU (la vista no lo garantiza: se aplica aqui)
    ORDER = ("segmento", "linea", "rango_monto_inferior", "rango_score_inferior", "subrogacion", "estado_garantia", "rango_plazo_inferior")
    DESC_ATTRS = ("subrogacion",)
