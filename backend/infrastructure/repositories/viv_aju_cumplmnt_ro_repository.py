"""Repositorio de carga masiva de Ajuste Cumplimiento RO para Vivienda (HU VIV_022). Llama ADMMPP_PR.SP_MERGE_VIV_AJU_CUMPLMNT_RO (el SP no se modifica aquí) y lee las
columnas del Excel de ADMMPP.TBL_CONF_GRID (get_columns_excel, comun: ConfGridColumns)."""
from typing import Any, Dict, List

from infrastructure.repositories.conf_grid_columns import ConfGridColumns
from infrastructure.repositories.generic_bulk_repository import GenericBulkRepository


class VivAjuCumplmntRoRepository(ConfGridColumns, GenericBulkRepository):
    def bulk_upsert(self, items: List[Dict[str, Any]], batch_size: int = 500) -> Dict[str, int]:
        return self.bulk_execute_sp(procedure_name="ADMMPP_PR.SP_MERGE_VIV_AJU_CUMPLMNT_RO", items=items, batch_size=batch_size, parameter_name="items_json", max_payload_bytes=5_000_000, min_batch_size=50, extra_params={"truncate": 1})
