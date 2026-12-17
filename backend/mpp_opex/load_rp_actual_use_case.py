"""Caso de uso de cargue masivo RP Actual Vivienda (patron del cargue del molde; el codigo real no esta disponible).
Reemplazo total solo si TODO valida; un cargue fallido no cambia nada (S020-1)."""
import logging

from . import config
from .domain import LoadResult, err
from .ports import RepositoryError
from .rp_actual_domain import validate_file

log = logging.getLogger(__name__)


class LoadRpActualUseCase:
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
        except Exception:
            log.exception("No se pudo auditar el cargue rechazado")
        return LoadResult(False, errors=errors)
