"""Caso de uso de cargue masivo de Planta comercial (HU TO_116). Patron de load_commercial_plant_use_case.py del real (codigo no
disponible: este es codigo propio del sandbox). Aqui vive SOLO lo que el SP no cubre: la estructura del Excel (ilegible, vacio,
columnas faltantes o duplicadas, sin registros) y la conversion de celdas a texto. El rechazo de Codigo duplicado (criterio 1, S116-1:
sin mayusculas ni espacios, cargue completo) lo hace el SP existente SP_INSERT_PLANTA_COMERCIAL con su mensaje real, que se devuelve
tal cual: ya NO se valida aqui (sin duplicar la regla). Sin SQL, sin Azure Functions."""
import json
import logging
from datetime import datetime, timezone

import config
from domain.entities.parameters_administration.file_load_control import FileLoadControl
from domain.exceptions import RepositoryError
from infrastructure.repositories.commercial_plant_repository import CommercialPlantRepository
from infrastructure.repositories.file_load_control_repository import FileLoadControlRepository
from utils.parameters_helpers import LoadResult, cell_text, err, iso, read_table

log = logging.getLogger(__name__)
# Mensaje REAL del SP existente SP_INSERT_PLANTA_COMERCIAL (Kora). Solo sirve para clasificar el codigo de error; el texto que ve el
# usuario es el que devuelve el SP. tests/test_sp_contract.py comprueba que coincide con el SQL del sandbox.
SP_DUPLICATE_MESSAGE = "El archivo contiene códigos comerciales duplicados."
_JSON_KEYS = ("Codigo", "UsuarioComercialOriginador", "ZonaComercial")  # en el orden de las columnas del Excel (S116-2)


def read_items(data, user, processed_at):
    """bytes xlsx -> (items para @items_json, errores de estructura)."""
    cols = config.CONFIG_JSON_COMMERCIAL_PLANT["VALID_COLUMNS"]
    rows, errors = read_table(data, cols)
    if errors:
        return [], errors
    items = []
    for _, cells in rows:
        item = {key: cell_text(cells[col]) for col, key in zip(cols, _JSON_KEYS)}  # codigo numerico de Excel (1001.0) -> "1001"
        item.update(UserName=user, ProcessedDate=processed_at.strftime("%Y-%m-%dT%H:%M:%S"))
        items.append(item)
    return items, []


def _utcnow():
    return datetime.now(timezone.utc).replace(microsecond=0, tzinfo=None)


class LoadCommercialPlantUseCase:
    def __init__(self, repository: CommercialPlantRepository, file_load_control: FileLoadControlRepository, clock=_utcnow):
        self.repo = repository
        self.control = file_load_control
        self.clock = clock

    def execute(self, file_bytes, file_name, user):
        processed_at = self.clock()
        items, errors = read_items(file_bytes, user, processed_at)
        if errors:
            return self._reject(user, file_name, errors)
        try:
            res = self.repo.merge(json.dumps(items, ensure_ascii=False), True)  # reemplazo total
        except RepositoryError as exc:
            log.error("Fallo de repositorio en cargue: %s", exc)
            return self._reject(user, file_name, [err("ERROR_REPOSITORIO", "No se pudo guardar el cargue; no se modifico la informacion")])
        if not res.ok:
            code = "LLAVE_DUPLICADA" if res.message == SP_DUPLICATE_MESSAGE else "VALIDACION_SP"
            return self._reject(user, file_name, [err(code, res.message)])  # mensaje del SP, tal cual
        self.control.log_load(FileLoadControl(config.COMMERCIAL_PLANT, user, "EXITOSO", file_name, res.insertados,
                                              res.registros_anteriores, None, processed_at))
        return LoadResult(True, res.insertados, res.registros_anteriores, [], iso(processed_at))

    def _reject(self, user, file_name, errors):
        try:
            self.control.log_load(FileLoadControl(config.COMMERCIAL_PLANT, user, "RECHAZADO", file_name,
                                                  detalle="; ".join(e["mensaje"] for e in errors[:5])))
        except Exception:
            log.exception("No se pudo auditar el cargue rechazado")
        return LoadResult(False, errors=errors)
