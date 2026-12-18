"""EstamentoRepository (TO_100): acceso a datos de ADMMPP.TBL_ESTAMENTOS por la vista ADMMPP_PR.VW_ESTAMENTOS y el SP
ADMMPP_PR.SP_CRUD_ESTAMENTOS. REUTILIZA por herencia las lecturas (GenericCrudParametersRepository) y las escrituras por SP
(ParameterizedCrudSpRepository); aqui solo se declara el mapeo y la CONSULTA de uso. NO decide el bloqueo de eliminacion
(regla de negocio, TO_100 S100-2): eso lo hace DeleteEntityParamUseCase con el resultado de count_usage.
Tabla general (sin modulo): los estamentos los usan las aprobaciones de Libre Inversion, cuyas tablas reales tampoco llevan
modulo (p. ej. TBL_TASAS_OPEX)."""
from domain.entities.parameters_administration.estamento import Estamento
from infrastructure.repositories.parameterized_crud_sp_repository import ParameterizedCrudSpRepository

# Tablas de aprobacion que referencian al estamento y la columna FK. NO_DEFINIDO: DDL real no disponible; en el sandbox
# son tablas FICTICIAS (db/sql/11) y en el banco se consulta con los repositorios de establishment_approval /
# special_establishment_approval existentes (ver docs/CAMBIOS_POR_CAPA.md).
USAGE_TABLES = ("ADMMPP.TBL_APROB_ESTABLECIMIENTO", "ADMMPP.TBL_APROB_ESTAMENTO_ESPECIALES")
USAGE_COLUMN = "NUM_ID_ESTAMENTO"


class EstamentoRepository(ParameterizedCrudSpRepository):
    ENTITY = Estamento
    VIEW = "ADMMPP_PR.VW_ESTAMENTOS"
    SP = "ADMMPP_PR.SP_CRUD_ESTAMENTOS"
    # TO_100: texto LITERAL de la HU (no S0 v2). Igual al que lanza el SP; {desc} no se usa.
    DUP_MESSAGE = "el registro que se intenta crear ya se encuentra incluido dentro del parámetro"
    AUDIT_KEY = "estamentos"
    ID_COLUMN = "NUM_ID_ESTAMENTO"
    # Mapeo explicito (columna fisica -> atributo del dominio), en el orden del SELECT y del resultado del SP
    COLUMNS = (("NUM_ID_ESTAMENTO", "id"), ("STR_DESCRIPCION", "descripcion"),
               ("STR_USUARIO_ACTUALIZACION", "usuario_actualizacion"), ("DTM_FECHA_ACTUALIZACION", "fecha_actualizacion"))

    def count_usage(self, id_: int) -> int:
        """Cuantas filas de las tablas de aprobacion usan el estamento. Solo consulta: no decide nada."""
        return sum(self._all("SELECT COUNT(*) FROM %s WHERE %s = ?" % (t, USAGE_COLUMN), (id_,))[0][0] for t in USAGE_TABLES)
