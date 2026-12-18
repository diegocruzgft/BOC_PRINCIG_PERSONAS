"""HomeLoanInsuranceRepository (VIV_023): acceso a datos de ADMMPP.TBL_VIV_SEGUROS por la vista ADMMPP_PR.VW_VIV_SEGUROS y el SP
ADMMPP_PR.SP_CRUD_VIV_SEGUROS. REUTILIZA por herencia las lecturas (GenericCrudParametersRepository) y las escrituras por SP
(ParameterizedCrudSpRepository); aqui solo se declara el mapeo. Sin reglas de negocio: que no haya borrado fisico y que el
catalogo ofrezca solo Activos lo decide el caso de uso; get_catalog(only_active) solo filtra si se lo piden.
Tabla de Vivienda: lleva el modulo VIV (TBL_VIV_SEGUROS)."""
from domain.entities.parameters_home_loan.home_loan_insurance import HomeLoanInsurance
from infrastructure.repositories.parameterized_crud_sp_repository import ParameterizedCrudSpRepository


class HomeLoanInsuranceRepository(ParameterizedCrudSpRepository):
    ENTITY = HomeLoanInsurance
    VIEW = "ADMMPP_PR.VW_VIV_SEGUROS"
    SP = "ADMMPP_PR.SP_CRUD_VIV_SEGUROS"
    # VIV_023, patron SP_CRUD_VIV_*: "El <entidad> <descripcion> ya existe." Igual al que arma el SP.
    DUP_MESSAGE = "El seguro {desc} ya existe."
    AUDIT_KEY = "seguros_vivienda"
    ID_COLUMN = "NUM_ID_SEGURO"
    STATE_COLUMN = "BLN_ESTADO"
    # Mapeo explicito (columna fisica -> atributo del dominio), en el orden del SELECT y del resultado del SP
    COLUMNS = (("NUM_ID_SEGURO", "id"), ("STR_DESCRIPCION", "descripcion"), ("BLN_ESTADO", "estado"),
               ("STR_USUARIO_ACTUALIZACION", "usuario_actualizacion"), ("DTM_FECHA_ACTUALIZACION", "fecha_actualizacion"))
