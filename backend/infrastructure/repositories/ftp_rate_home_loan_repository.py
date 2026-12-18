"""FtpRateHomeLoanRepository: acceso a datos del parametro Factor Ajuste FTP Vivienda (VIV-014). Solo declara su entidad, sus objetos SQL y el mapeo explicito
columna fisica -> atributo; las sentencias son las de HomeLoanParamRepository (mismo patron SP_MERGE_VIV_<PARAM>).
Vista: config.VIEWS_BY_PARAM_TYPE['factor_ajuste_ftp_vivienda']. SP por alinear con SP_MERGE_VIV_FACTOR_AJUSTE_FTP. ESCRITO Y NO EJECUTADO."""
from domain.entities.parameters_home_loan.ftp_rate_home_loan import FtpRateHomeLoan
from infrastructure.repositories.home_loan_param_repository import HomeLoanParamRepository


class FtpRateHomeLoanRepository(HomeLoanParamRepository):
    PARAM_TYPE = "factor_ajuste_ftp_vivienda"
    ENTITY = FtpRateHomeLoan
    AUDIT_TABLE = "ADMMPP.TBL_VIV_AUD_FACTOR_AJUSTE_FTP"
    SP_MERGE = "ADMMPP_PR.SP_MERGE_VIV_FACTOR_AJUSTE_FTP"
    SP_REJECT = "ADMMPP_PR.SP_RCHZ_VIV_FACTOR_AJUSTE_FTP"
    SP_UPDATE = "ADMMPP_PR.SP_CRUD_VIV_FACTOR_AJUSTE_FTP"
    CATALOGS = ("productos", "tipos_tasa", "plazos_por_producto")
    USES_PRODUCT = False
    # Mapeo explicito (columna fisica -> atributo del dominio), en el orden del SELECT
    _COLUMNS = (
        ("STR_PRODUCTO", "producto"),
        ("STR_TIPO_TASA", "tipo_tasa"),
        ("NUM_PLAZO", "plazo"),
        ("NUM_FACTOR_AJUSTE_FTP", "factor_ajuste_ftp"),
        ("DTM_FECHA_CARGUE", "fecha_cargue"),
        ("STR_USUARIO_CARGUE", "usuario_cargue"),
    )
    # Orden ascendente de la HU (la vista no lo garantiza: se aplica aqui)
    ORDER = ("producto", "tipo_tasa", "plazo")
    DESC_ATTRS = ()
