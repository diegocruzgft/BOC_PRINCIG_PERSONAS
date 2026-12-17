"""Caso de uso de cargue masivo OPEX Vivienda (patron de load_opex_params_use_case.py; el codigo real no esta
disponible, este es codigo propio del sandbox). Reemplazo total solo si TODO valida; un cargue fallido no cambia nada."""
import logging

from . import config
from .domain import LoadResult, err, validate_file
from .ports import RepositoryError

log = logging.getLogger(__name__)


class LoadOpexViviendaUseCase:
    def __init__(self, repository):
        self.repo = repository

    def execute(self, file_bytes, file_name, user):
        catalogs = self.repo.get_catalogs(config.producto_vivienda())
        records, errors = validate_file(file_bytes, catalogs)
        if errors:
            return self._reject(user, file_name, errors)
        try:
            out = self.repo.replace_all(records, user, file_name)
        except RepositoryError as exc:
            log.error("Fallo de repositorio en cargue: %s", exc)
            return self._reject(user, file_name, [err("ERROR_REPOSITORIO", "No se pudo guardar el cargue; no se modifico la informacion")])
        return LoadResult(True, out["loaded"], out["replaced"], [], out["fecha_hora"])

    def _reject(self, user, file_name, errors):
        try:
            self.repo.log_rejection(user, file_name, "; ".join(e["mensaje"] for e in errors[:5]))
        except Exception:  # la auditoria del rechazo no debe tapar el error de validacion
            log.exception("No se pudo auditar el cargue rechazado")
        return LoadResult(False, errors=errors)
