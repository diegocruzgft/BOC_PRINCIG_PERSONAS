"""Caso de uso de cargue masivo de Tasas segmentos especiales (HU TO_114). Patron de load_special_segments_use_case.py del real (codigo
no disponible: este es codigo propio del sandbox). Aqui vive SOLO lo que el SP no cubre: la estructura del Excel (ilegible, vacio,
columnas faltantes o duplicadas, sin registros) y la conversion de celdas a texto. Las validaciones de negocio (obligatorios, tasa,
catalogos S114-3) las hace el SP (pasos 1 a 8) y su mensaje se devuelve tal cual (sin duplicarlas aqui). Cada cargue exitoso BORRA TODO
lo anterior (criterio 2, @truncate = 1); uno fallido no cambia nada. Sin SQL, sin Azure Functions."""
import json
import logging
from datetime import datetime, timezone

import config
from domain.entities.parameters_administration.file_load_control import FileLoadControl
from domain.exceptions import RepositoryError
from infrastructure.repositories.file_load_control_repository import FileLoadControlRepository
from infrastructure.repositories.specialSegments_repository import SpecialSegmentsRepository
from utils.parameters_helpers import LoadResult, cell_text, err, iso, read_table

log = logging.getLogger(__name__)
# propiedad JSON (PascalCase, la que lee el SP) de cada campo, en el orden de las columnas del Excel
_JSON_KEYS = ("SegmentoEspecial", "Segmento", "Destino", "SeguroCuotaProtegida", "SeguroViveLaVida", "TasaEspecialMv",
              "FechaVigencia", "Estado")


def read_items(data, user, processed_at):
    """bytes xlsx -> (items para @items_json, errores de estructura)."""
    cols = config.CONFIG_JSON_SPECIAL_SEGMENTS["VALID_COLUMNS"]
    rows, errors = read_table(data, cols)
    if errors:
        return [], errors
    items = []
    for _, cells in rows:
        item = {key: cell_text(cells[col]) for col, key in zip(cols, _JSON_KEYS)}
        item.update(UserName=user, ProcessedDate=processed_at.strftime("%Y-%m-%dT%H:%M:%S"))
        items.append(item)
    return items, []


def _utcnow():
    return datetime.now(timezone.utc).replace(microsecond=0, tzinfo=None)


class LoadSpecialSegmentsUseCase:
    def __init__(self, repository: SpecialSegmentsRepository, file_load_control: FileLoadControlRepository, clock=_utcnow):
        self.repo = repository
        self.control = file_load_control
        self.clock = clock

    def execute(self, file_bytes, file_name, user):
        processed_at = self.clock()
        items, errors = read_items(file_bytes, user, processed_at)
        if errors:
            return self._reject(user, file_name, errors)
        try:
            res = self.repo.merge(json.dumps(items, ensure_ascii=False), True)  # criterio 2: @truncate = 1 borra todo
        except RepositoryError as exc:
            log.error("Fallo de repositorio en cargue: %s", exc)
            return self._reject(user, file_name, [err("ERROR_REPOSITORIO", "No se pudo guardar el cargue; no se modifico la informacion")])
        if not res.ok:
            return self._reject(user, file_name, [err("VALIDACION_SP", res.message)])  # mensaje del SP, tal cual
        self.control.log_load(FileLoadControl(config.SPECIAL_SEGMENTS, user, "EXITOSO", file_name, res.insertados,
                                              res.registros_anteriores, None, processed_at))
        return LoadResult(True, res.insertados, res.registros_anteriores, [], iso(processed_at))

    def _reject(self, user, file_name, errors):
        try:
            self.control.log_load(FileLoadControl(config.SPECIAL_SEGMENTS, user, "RECHAZADO", file_name,
                                                  detalle="; ".join(e["mensaje"] for e in errors[:5])))
        except Exception:
            log.exception("No se pudo auditar el cargue rechazado")
        return LoadResult(False, errors=errors)
