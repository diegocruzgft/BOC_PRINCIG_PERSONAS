"""TargetProfitabilityHomeLoanRepository: acceso a datos del parametro RO Vivienda (VIV-021). Solo declara su entidad, sus objetos SQL, el contrato del SP de cargue (SP_SPEC) y el
mapeo explicito columna de la vista -> atributo; las sentencias son las de HomeLoanParamRepository. El SP_MERGE_VIV_<PARAM> es NUEVO
y sigue el patron de SP_MERGE_VIV_FACTOR_AJUSTE_FTP (14 pasos, @items_json/@truncate, salida ok/message; mensaje de duplicado S0 v2).
No audita: la auditoria la escribe el repositorio. Vista: config.VIEWS_BY_PARAM_TYPE. ESCRITO Y NO EJECUTADO."""
from domain.entities.parameters_home_loan.target_profitability_home_loan import TargetProfitabilityHomeLoan
from infrastructure.repositories.home_loan_param_repository import HomeLoanParamRepository
from infrastructure.repositories.sp_spec import INT64_MAX, Cat, Int, Pct, SpSpec


class TargetProfitabilityHomeLoanRepository(HomeLoanParamRepository):
    PARAM_TYPE = "ro_vivienda"
    ENTITY = TargetProfitabilityHomeLoan
    TABLE = "ADMMPP.TBL_VIV_RENTAB_OBJ"
    AUDIT_TABLE = "ADMMPP.TBL_VIV_AUDITORIA_RENTAB_OBJ"
    SP_MERGE = "ADMMPP_PR.SP_MERGE_VIV_RENTAB_OBJ"
    SP_REJECT = None
    SP_SPEC = SpSpec(
        param_type=PARAM_TYPE, hu="VIV_021", sp=SP_MERGE, table=TABLE, real=False,
        fields=(
            Cat("segmento", "segmentos", "NUM_ID_SEGMENTO", "Segmento", key=True),
            Cat("linea", "lineas", "NUM_ID_PRODUCTOS_TIPO_CREDITO", "Línea", key=True),
            Cat("destino", "destinos", "NUM_ID_DESTINO", "Destino", key=True),
            Cat("tipo_tasa", "tipos_tasa", "NUM_ID_TIPO_TASA", "Tipo tasa", key=True),
            Int("rango_score_inferior", "NUM_RANGO_SCORE_INFERIOR", "Rango score inferior", hi=1000, key=True),
            Int("rango_monto_inferior", "NUM_RANGO_MONTO_INFERIOR", "Rango monto inferior", hi=INT64_MAX, key=True),
            Int("rango_plazo_inferior", "NUM_RANGO_PLAZO_INFERIOR", "Rango plazo inferior", hi=1000, key=True),
            Cat("cluster", "clusters", "NUM_ID_CLUSTER", "Clúster", key=True),
            Cat("rango_cluster", "rangos_cluster", "NUM_ID_RANGO_CLUSTER", "Rango clúster", key=True),
            Pct("rentabilidad_objetivo", "NUM_RENTABILIDAD_OBJETIVO", "Rentabilidad objetivo", -1, 1),
            Pct("cumplimiento_ro", "NUM_CUMPLIMIENTO_RO", "Cumplimiento RO", -1, 1),
        ))
    # Mapeo explicito (columna de la vista -> atributo del dominio), en el orden del SELECT
    _COLUMNS = (
        ("STR_SEGMENTO", "segmento"),
        ("STR_LINEA", "linea"),
        ("STR_DESTINO", "destino"),
        ("STR_TIPO_TASA", "tipo_tasa"),
        ("NUM_RANGO_SCORE_INFERIOR", "rango_score_inferior"),
        ("NUM_RANGO_MONTO_INFERIOR", "rango_monto_inferior"),
        ("NUM_RANGO_PLAZO_INFERIOR", "rango_plazo_inferior"),
        ("STR_CLUSTER", "cluster"),
        ("STR_RANGO_CLUSTER", "rango_cluster"),
        ("NUM_RENTABILIDAD_OBJETIVO", "rentabilidad_objetivo"),
        ("NUM_CUMPLIMIENTO_RO", "cumplimiento_ro"),
        ("DTM_FECHA_CREACION", "fecha_cargue"),
        ("STR_USUARIO_CREACION", "usuario_cargue"),
    )
    # Orden ascendente de la HU (la vista no lo garantiza: se aplica aqui)
    ORDER = ("segmento", "linea", "destino", "tipo_tasa", "rango_score_inferior", "rango_monto_inferior", "rango_plazo_inferior", "cluster", "rango_cluster")
    DESC_ATTRS = ()
