"""SUSTITUTO DE SANDBOX de GenericBulkRepository del backend real (su codigo no esta disponible aqui). Aporta a los repositorios de
cargue masivo: self.db.fetch_all (consulta parametrizada con :nombre) y bulk_execute_sp (envia los items como JSON a un SP en lotes e
interpreta su fila ok/message/insertados/actualizados/afectados). En el real se reutiliza el existente por nombre y se borra este archivo.
ESCRITO Y NO EJECUTADO contra SQL Server. Reglas de este sustituto:
  * Lote = hasta batch_size items; si el JSON del lote pasa de max_payload_bytes, el lote se reduce a la mitad hasta min_batch_size;
    si aun asi pasa, lanza RepositoryError.
  * extra_params (p. ej. truncate=1) va en el primer lote; en los siguientes 'truncate' se envia 0 para no borrar lo ya cargado.
  * Se detiene en el primer lote con ok = 0 y devuelve ese resultado; si todos pasan, devuelve los contadores sumados.
  * Los lotes NO comparten transaccion: con mas de un lote el todo-o-nada solo vale dentro de cada lote (ver informe)."""
import json
import re
from typing import Any, Dict, List, Optional

from domain.entities.parameters_administration.sp_load_result import SpLoadResult
from domain.exceptions import RepositoryError
from infrastructure import database

_IDENTIFIER = re.compile(r"[A-Za-z_][A-Za-z0-9_]*(\.[A-Za-z_][A-Za-z0-9_]*)?")
_NAMED_PARAM = re.compile(r":([A-Za-z_][A-Za-z0-9_]*)")


class SandboxDb:
    def __init__(self, connect):
        self._connect = connect

    def fetch_all(self, sql: str, params: Optional[Dict[str, Any]] = None) -> list:
        """Consulta con parametros con nombre (:str_id) -> '?' de pyodbc, en el orden en que aparecen."""
        names = _NAMED_PARAM.findall(sql)
        with self._connect() as cn:
            return cn.cursor().execute(_NAMED_PARAM.sub("?", sql), [(params or {})[n] for n in names]).fetchall()


class GenericBulkRepository:
    def __init__(self, connect=None):
        self._connect = connect or database.connect
        self.db = SandboxDb(self._connect)

    def _all(self, sql, params=()):
        with self._connect() as cn:
            return cn.cursor().execute(sql, params).fetchall()

    @staticmethod
    def _split(items: List[Dict[str, Any]], batch_size: int, max_payload_bytes: int, min_batch_size: int):
        pending, batches = list(items), []
        while pending:
            size = max(1, min(batch_size, len(pending)))
            while len(json.dumps(pending[:size], ensure_ascii=False).encode("utf-8")) > max_payload_bytes:
                if size <= min_batch_size or size == 1:
                    raise RepositoryError("El lote de carga supera el tamaño maximo permitido.")
                size = max(min_batch_size, size // 2)
            batches.append(pending[:size])
            pending = pending[size:]
        return batches or [[]]

    def bulk_execute_sp(self, procedure_name: str, items: List[Dict[str, Any]], batch_size: int, parameter_name: str,
                        max_payload_bytes: int, min_batch_size: int, extra_params: Optional[Dict[str, Any]] = None) -> SpLoadResult:
        extra = extra_params or {}
        if not _IDENTIFIER.fullmatch(procedure_name) or not all(_IDENTIFIER.fullmatch(k) for k in [parameter_name, *extra]):
            raise RepositoryError("Nombre de procedimiento o parametro no valido.")
        total = [0, 0, 0]
        for number, batch in enumerate(self._split(items, batch_size, max_payload_bytes, min_batch_size)):
            values = {k: (0 if number and k == "truncate" else v) for k, v in extra.items()}
            sql = "EXEC %s @%s=?%s" % (procedure_name, parameter_name, "".join(", @%s=?" % k for k in values))
            with self._connect() as cn:
                row = cn.cursor().execute(sql, [json.dumps(batch, ensure_ascii=False), *values.values()]).fetchone()
            if not bool(row[0]):
                return SpLoadResult(False, row[1])
            total = [t + (v or 0) for t, v in zip(total, row[2:5])]
        return SpLoadResult(True, None, *total)

    def get_columns_excel(self, str_id: str) -> List[str]:
        """Encabezados del Excel de un cargue: ADMMPP.TBL_CONF_GRID.COLUMNS_EXCEL (arreglo JSON), buscado por STR_ID (sin mayusculas ni espacios)."""
        if not isinstance(str_id, str) or not str_id.strip():
            raise ValueError("El parámetro 'str_id' es obligatorio.")
        str_id = str_id.strip().upper()
        result = self.db.fetch_all("SELECT COLUMNS_EXCEL FROM ADMMPP.TBL_CONF_GRID WHERE UPPER(LTRIM(RTRIM(STR_ID))) = :str_id;",
                                   {"str_id": str_id})
        if not result:
            raise ValueError(f"No existe configuración de columnas Excel para '{str_id}'.")
        columns_excel_json = result[0][0]
        if columns_excel_json is None:
            raise ValueError(f"La configuración '{str_id}' no tiene COLUMNS_EXCEL.")
        try:
            columns_excel = json.loads(columns_excel_json)
        except (json.JSONDecodeError, TypeError) as error:
            raise ValueError(f"COLUMNS_EXCEL de '{str_id}' no contiene un JSON válido.") from error
        if not isinstance(columns_excel, list):
            raise ValueError(f"COLUMNS_EXCEL de '{str_id}' debe ser un array JSON.")
        columns_excel = [c.strip() for c in columns_excel if isinstance(c, str) and c.strip()]
        if not columns_excel:
            raise ValueError(f"COLUMNS_EXCEL de '{str_id}' no contiene columnas válidas.")
        return list(dict.fromkeys(columns_excel))
