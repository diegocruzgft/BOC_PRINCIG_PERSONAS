"""SUSTITUTO DE SANDBOX de GenericBulkRepository del codigo del equipo (no disponible aqui). Mismo uso que la plantilla:
bulk_execute_sp(procedure_name, items, batch_size, parameter_name, max_payload_bytes, min_batch_size, extra_params).
`db` es el acceso a datos del equipo: aqui solo se exige fetch_all(sql, params) y execute_sp(procedure_name, params) -> fila de salida
del SP (dict o tupla con ok, message, insertados, actualizados, afectados). La conexion real y el SQL Server no existen en el sandbox.
Lotes: el SP valida cada lote; con truncate solo el primer lote reemplaza la tabla (los siguientes se agregan), asi que un rechazo
en un lote posterior deja cargados los anteriores (limite conocido del cargue por lotes; con menos de batch_size filas es una sola llamada)."""
import json
from typing import Any, Dict, Iterator, List, Optional

from utils.errors import AppError


class GenericBulkRepository:
    def __init__(self, db):
        self.db = db

    def bulk_execute_sp(self, procedure_name: str, items: List[Dict[str, Any]], batch_size: int, parameter_name: str,
                        max_payload_bytes: int, min_batch_size: int, extra_params: Optional[Dict[str, Any]] = None) -> Dict[str, int]:
        totals = {"insertados": 0, "actualizados": 0, "afectados": 0}
        batches = list(self._batches(items, batch_size, max_payload_bytes, min_batch_size)) or [[]]
        for number, batch in enumerate(batches):
            params = {parameter_name: json.dumps(batch, ensure_ascii=False), **(extra_params or {})}
            if number > 0 and "truncate" in params:
                params["truncate"] = 0
            row = self.db.execute_sp(procedure_name, params)
            if row is not None and not isinstance(row, dict):  # fila como tupla (ok, message, insertados, actualizados, afectados), p. ej. VIV_018
                row = dict(zip(("ok", "message", "insertados", "actualizados", "afectados"), row))
            if not row.get("ok"):
                raise AppError(message=row.get("message") or "El procedimiento rechazó la carga.", code="VALIDATION_ERROR", details={"source": "stored_procedure", "procedure": procedure_name})
            for key in totals:
                totals[key] += row.get(key) or 0
        return totals

    def _batches(self, items: List[Dict[str, Any]], batch_size: int, max_payload_bytes: int, min_batch_size: int) -> Iterator[list]:
        for start in range(0, len(items), batch_size):
            yield from self._fit(items[start:start + batch_size], max_payload_bytes, min_batch_size)

    def _fit(self, chunk: list, max_payload_bytes: int, min_batch_size: int) -> Iterator[list]:
        if len(chunk) <= min_batch_size or len(json.dumps(chunk, ensure_ascii=False).encode("utf-8")) <= max_payload_bytes:
            yield chunk
            return
        middle = len(chunk) // 2
        yield from self._fit(chunk[:middle], max_payload_bytes, min_batch_size)
        yield from self._fit(chunk[middle:], max_payload_bytes, min_batch_size)
