"""ParameterizedCrudSpRepository: ESCRITURAS genericas (crear, editar, eliminar) de las tablas administrables llamando al
SP_CRUD_* de la entidad (SP = ADMMPP_PR.SP_CRUD_<...>; transaccion, auditoria y llave de unicidad dentro del SP).
Extiende GenericCrudParametersRepository. SOLO accede a datos: no decide si algo es duplicado, esta en uso o se puede
borrar (eso lo decide el caso de uso). Componente REAL de mismo nombre (no esta en este repo): sustituto minimo; ver
docs/CAMBIOS_POR_CAPA.md. ESCRITO Y NO EJECUTADO: no hay SQL Server ni pyodbc.
Los THROW del SP se traducen a excepciones de infraestructura: error 50011 (duplicado) -> DuplicateKeyError con el MENSAJE QUE EMITE
EL SP (el texto lo decide el SP; el caso de uso lo propaga); 'ERR_NO_ENCONTRADO' -> RecordNotFoundError; otro -> RepositoryError.
NO VERIFICADO sin SQL Server: la extraccion del texto del error de pyodbc (formato '[SQL Server]<texto> (50011)') es una suposicion."""
import re

from infrastructure.repositories.generic_crud_parameters_repository import GenericCrudParametersRepository
from domain.exceptions import DuplicateKeyError, RecordNotFoundError, RepositoryError


class ParameterizedCrudSpRepository(GenericCrudParametersRepository):
    SP = ""   # ADMMPP_PR.SP_CRUD_...
    DUP_MESSAGE = ""   # texto de duplicado que emite el SP; {desc} = descripcion. El doble en memoria lo reproduce igual

    def _call(self, accion, id_, entity, user):
        estado = getattr(entity, "estado", None)
        try:
            with self._connect() as cn:
                return cn.cursor().execute(
                    "EXEC %s @ACCION=?, @ID=?, @DESCRIPCION=?, @LLAVE=?, @ESTADO=?, @USUARIO=?" % self.SP,
                    (accion, id_, getattr(entity, "descripcion", None), getattr(entity, "descripcion_llave", None),
                     None if estado is None else (1 if estado else 0), user)).fetchone()
        except Exception as exc:
            msg = str(exc)
            if "(50011)" in msg:
                found = re.search(r"\[SQL Server\](.*?) \(50011\)", msg, re.S)
                raise DuplicateKeyError(found.group(1).strip() if found else msg)
            if "ERR_NO_ENCONTRADO" in msg:
                raise RecordNotFoundError(msg)
            raise RepositoryError(msg)  # el SP hizo ROLLBACK

    def create(self, entity, user: str):
        """ID consecutivo automatico. -> entidad creada."""
        return self._entity(self._call("C", None, entity, user))

    def update(self, entity, user: str):
        """entity.id es el registro a editar. -> entidad editada."""
        return self._entity(self._call("U", entity.id, entity, user))

    def delete(self, id_: int, user: str) -> None:
        self._call("D", id_, None, user)
