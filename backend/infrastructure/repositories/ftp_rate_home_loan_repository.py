"""FtpRateHomeLoanRepository: acceso a datos del parametro Factor Ajuste FTP Vivienda (VIV-014). Los objetos YA EXISTEN en la BD real
(TBL_VIV_FACTOR_AJUSTE_FTP, VW_VIV_FACTOR_AJUSTE_FTP, SP_MERGE_VIV_FACTOR_AJUSTE_FTP): el repositorio los usa tal cual y no crea ni
modifica nada; solo declara el contrato del SP (SP_SPEC) y el mapeo columna de la vista -> atributo. Las sentencias son las de
HomeLoanParamRepository. ESCRITO Y NO EJECUTADO.
Columnas de la vista real (referencia sf216_sp_reference): STR_ID, numIDProducto, strDescripcionProducto, numIDTipoTasa, strTipoTasa,
numPlazo, numFactorAjusteFtpDecimal y el valor en porcentaje. La vista no trae usuario ni fecha de creacion: el ultimo cargue sale
de la auditoria. Mensaje de duplicado del SP real: 'El registro que intenta cargar ya existe para el producto <producto>'.
Edicion manual (CA6): SP_CRUD_VIV_FACTOR_AJUSTE_FTP es una PROPUESTA de SP nuevo (la BD real solo tiene el SP_MERGE)."""
from domain.entities.parameters_home_loan.ftp_rate_home_loan import FtpRateHomeLoan
from infrastructure.repositories.home_loan_param_repository import HomeLoanParamRepository
from infrastructure.repositories.sp_spec import Cat, Int, Pct, SpSpec


class FtpRateHomeLoanRepository(HomeLoanParamRepository):
    PARAM_TYPE = "factor_ajuste_ftp_vivienda"
    ENTITY = FtpRateHomeLoan
    TABLE = "ADMMPP.TBL_VIV_FACTOR_AJUSTE_FTP"
    AUDIT_TABLE = "ADMMPP.TBL_VIV_AUDITORIA_CARGUES"   # SOLO SANDBOX, compartida (la auditoria real es TBL_CONFIG_AUDITORIA_PARAMETROS, DDL desconocido)
    AUDIT_PARAM = "factor_ajuste_ftp_vivienda"
    SP_MERGE = "ADMMPP_PR.SP_MERGE_VIV_FACTOR_AJUSTE_FTP"   # SP real, no se modifica
    SP_REJECT = None
    SP_UPDATE = "ADMMPP_PR.SP_CRUD_VIV_FACTOR_AJUSTE_FTP"   # PROPUESTA de SP nuevo
    # Contrato del SP real (pasos 1 a 14). La Producto/Tipo Tasa se mapean contra TBL_PRODUCTOS (STR_DESCRIPCION) y TBL_TIPO_TASA_GEN
    # (STR_DSCRP_TIPO); el plazo contra TBL_PRODUCTO_PLAZOS del producto de la fila.
    SP_SPEC = SpSpec(
        param_type=PARAM_TYPE, hu="VIV_014", sp=SP_MERGE, table=TABLE, real=True, dup_style="producto", check_decimals=False,
        fields=(
            Cat("producto", "productos", "NUM_ID_PRODUCTO", "Producto", key=True),
            Cat("tipo_tasa", "tipos_tasa", "NUM_ID_TIPO_TASA", "Tipo Tasa", key=True),
            Int("plazo", "NUM_PLAZO", "Plazo", key=True, plazo_con="producto"),
            Pct("factor_ajuste_ftp", "NUM_FACTOR_AJUSTE_FTP", "Factor Ajuste FTP", -1, 1,
                range_message="El factor de ajuste FTP debe estar entre -100% y 100%."),
        ))
    # Mapeo explicito (columna de la vista real -> atributo del dominio), en el orden del SELECT
    _COLUMNS = (
        ("strDescripcionProducto", "producto"),
        ("strTipoTasa", "tipo_tasa"),
        ("numPlazo", "plazo"),
        ("numFactorAjusteFtpDecimal", "factor_ajuste_ftp"),
    )
    # Orden ascendente de la HU (la vista no lo garantiza: se aplica aqui)
    ORDER = ("producto", "tipo_tasa", "plazo")
    DESC_ATTRS = ()
