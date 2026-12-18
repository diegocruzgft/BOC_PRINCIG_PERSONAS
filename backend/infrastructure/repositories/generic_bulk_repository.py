"""Sustituto de sandbox de GenericBulkRepository del equipo (el codigo real no esta en este repositorio). Mismo contrato
de uso: bulk_execute_sp(procedure_name, items, batch_size, parameter_name, max_payload_bytes, min_batch_size, extra_params).
`db` expone fetch_all(sql, params) y execute_sp(procedure_name, params) -> fila ok/message/insertados/actualizados/afectados
(dict o tupla). Sustituto: con varios lotes, extra_params (p. ej. truncate=1) solo viaja en el primer lote; los demas llevan
truncate=0 para no borrar lo ya cargado."""
import json
from typing import Any, Dict, List, Optional

from utils.errors import AppError


class GenericBulkRepository:
    def __init__(self, db):
        self.db = db

    def bulk_execute_sp(self, procedure_name: str, items: List[Dict[str, Any]], batch_size: int = 500, parameter_name: str = "items_json",
                        max_payload_bytes: int = 5_000_000, min_batch_size: int = 50, extra_params: Optional[Dict[str, Any]] = None) -> int:
        """Envia los items al SP en lotes (el lote se reduce a la mitad, hasta min_batch_size, si el JSON supera
        max_payload_bytes). Si el SP responde ok=0 lanza AppError VALIDATION_ERROR con su message. Devuelve la suma de afectados."""
        extra = dict(extra_params or {})
        total, first, start = 0, True, 0
        size = max(batch_size, 1)
        while start < len(items):
            batch = items[start:start + size]
            payload = json.dumps(batch, ensure_ascii=False)
            if len(payload.encode("utf-8")) > max_payload_bytes and size > min_batch_size:
                size = max(size // 2, min_batch_size)
                continue
            params = {parameter_name: payload, **extra}
            if not first and "truncate" in params:
                params["truncate"] = 0
            result = self.db.execute_sp(procedure_name, params)
            if not isinstance(result, dict):  # fila de salida como tupla (ok, message, insertados, actualizados, afectados): SqlServerDb / doble de VIV_018
                result = dict(zip(("ok", "message", "insertados", "actualizados", "afectados"), result or ()))
            if not result.get("ok"):
                raise AppError(message=result.get("message") or "El procedimiento rechazó la carga.", code="VALIDATION_ERROR",
                               details={"source": "stored_procedure", "procedure": procedure_name})
            total += result.get("afectados") or 0
            first, start = False, start + len(batch)
        return total
