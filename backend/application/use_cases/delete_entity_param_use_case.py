"""Caso de uso generico de ELIMINAR un parametro administrable. REGLAS DE NEGOCIO aqui (no en el Repository ni en el SP):
  - la tabla debe admitir borrado (VIV_023 no: se inactiva con Estado, S023-2);
  - el registro debe existir;
  - TO_100 (S100-2): un estamento usado en las tablas de aprobacion (establecimiento y especiales) NO se elimina. El
    Repository solo consulta el uso (count_usage); decidir el bloqueo es de este caso de uso."""
import config
from application.use_cases.save_entity_param_use_case import parse_id
from domain.exceptions import BusinessRuleError, RecordNotFoundError


class DeleteEntityParamUseCase:
    def __init__(self, repository, spec):
        self.repo, self.spec = repository, spec

    def execute(self, id_, user):
        if not self.spec.deletable:
            raise BusinessRuleError("SIN_BORRADO", "Esta tabla no permite borrado: use el Estado Inactivo")
        id_ = parse_id(id_)
        if self.repo.get_by_id(id_) is None:
            raise BusinessRuleError("NO_ENCONTRADO", "No existe el registro con ID %s" % id_)
        if self.spec.block_delete_if_in_use and config.FLAGS["ESTAMENTO_BLOCK_DELETE_IF_IN_USE"] and self.repo.count_usage(id_) > 0:
            raise BusinessRuleError("EN_USO", self.spec.in_use_message)
        try:
            self.repo.delete(id_, user)
        except RecordNotFoundError:
            raise BusinessRuleError("NO_ENCONTRADO", "No existe el registro con ID %s" % id_)
        return {"id": id_, "eliminado": True}
