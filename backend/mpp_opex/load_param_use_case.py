"""Caso de uso GENERICO de cargue masivo (patron de load_*_use_case.py; el codigo real no esta disponible, este es codigo
propio del sandbox). Reemplazo total solo si TODO valida; un cargue fallido no cambia nada."""
import logging

from . import config
from .domain import LoadResult, err, validate_file
from .ports import RepositoryError

log = logging.getLogger(__name__)


class LoadParamUseCase:
    def __init__(self, repository, spec=None):
        from .specs import SPECS
        self.repo = repository
        self.spec = spec or SPECS[config.PARAM_TYPE]

    def execute(self, file_bytes, file_name, user):
        pt = self.spec.param_type
        catalogs = self.repo.get_catalogs(config.producto_vivienda())
        records, errors = validate_file(file_bytes, catalogs, self.spec)
        if errors:
            return self._reject(user, file_name, errors)
        try:
            out = self.repo.replace_all(records, user, file_name, param_type=pt)
        except RepositoryError as exc:
            log.error("Fallo de repositorio en cargue: %s", exc)
            return self._reject(user, file_name, [err("ERROR_REPOSITORIO", "No se pudo guardar el cargue; no se modifico la informacion")])
        return LoadResult(True, out["loaded"], out["replaced"], [], out["fecha_hora"])

    def _reject(self, user, file_name, errors):
        try:
            self.repo.log_rejection(user, file_name, "; ".join(e["mensaje"] for e in errors[:5]), param_type=self.spec.param_type)
        except Exception:  # la auditoria del rechazo no debe tapar el error de validacion
            log.exception("No se pudo auditar el cargue rechazado")
        return LoadResult(False, errors=errors)
