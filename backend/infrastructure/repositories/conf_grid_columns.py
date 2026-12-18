"""Lectura de las columnas del Excel de un cargue desde ADMMPP.TBL_CONF_GRID (STR_ID, COLUMNS_EXCEL = arreglo JSON de encabezados).
Comun a los repositorios Viv* (se mezcla con GenericBulkRepository): una sola copia del metodo get_columns_excel de la plantilla."""
import json
from typing import List


class ConfGridColumns:
    def get_columns_excel(self, str_id: str) -> List[str]:
        if not isinstance(str_id, str) or not str_id.strip():
            raise ValueError("El parámetro 'str_id' es obligatorio.")
        str_id = str_id.strip().upper()
        result = self.db.fetch_all("SELECT COLUMNS_EXCEL FROM ADMMPP.TBL_CONF_GRID WHERE UPPER(LTRIM(RTRIM(STR_ID))) = :str_id;", {"str_id": str_id})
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
