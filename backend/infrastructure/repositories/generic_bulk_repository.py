"""SUSTITUTO DE SANDBOX del GenericBulkRepository del codigo real del banco (no esta disponible). Solo lo que usan los repositorios
de cargue: bulk_execute_sp (lotes por tamano y por bytes, parametro JSON, extra_params) e interpretacion de la fila de salida
ok/message/insertados/actualizados/afectados del SP. `db` es un objeto con fetch_all(sql, params) y execute_sp(procedure_name, params)."""
import json
import re
from typing import Any, Dict, List, Optional

from utils.errors import AppError

_IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*(\.[A-Za-z_][A-Za-z0-9_]*)?$")


class GenericBulkRepository:
    def __init__(self, db):
        self.db = db

    def bulk_execute_sp(
        self,
        procedure_name: str,
        items: List[Dict[str, Any]],
        batch_size: int = 500,
        parameter_name: str = "items_json",
        max_payload_bytes: int = 5_000_000,
        min_batch_size: int = 50,
        extra_params: Optional[Dict[str, Any]] = None,
    ) -> int:
        """Envia los items al SP en lotes y devuelve la suma de `afectados`. Si el SP responde ok=0 lanza AppError con su message.
        extra_params viaja en el primer lote; en los siguientes `truncate` pasa a 0 (el reemplazo total solo se hace una vez)."""
        if not _IDENTIFIER.match(procedure_name) or not _IDENTIFIER.match(parameter_name):
            raise ValueError("Nombre de procedimiento o parámetro no válido.")
        extra_params = dict(extra_params or {})
        affected = 0
        position = 0
        first = True
        while position < len(items):
            size = max(1, batch_size)
            payload = json.dumps(items[position:position + size], ensure_ascii=False)
            while len(payload.encode("utf-8")) > max_payload_bytes and size > max(1, min_batch_size):
                size = max(max(1, min_batch_size), size // 2)
                payload = json.dumps(items[position:position + size], ensure_ascii=False)
            params = {parameter_name: payload, **extra_params}
            if not first and "truncate" in params:
                params["truncate"] = 0
            row = self.db.execute_sp(procedure_name, params)
            if not row or not row[0]:
                message = row[1] if row and len(row) > 1 else None
                raise AppError(message=message or "El procedimiento rechazó la carga.", code="VALIDATION_ERROR", details={"source": "stored_procedure", "procedure": procedure_name})
            affected += int(row[4] or 0)
            position += size
            first = False
        return affected
