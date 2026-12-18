"""Doble de pruebas del acceso a datos (`db`) de los repositorios Viv*: base simulada en memoria. fetch_all atiende solo la consulta a
TBL_CONF_GRID; execute_sp reproduce el SP con el MISMO doble de los 14 pasos que usa el repositorio de parametros
(in_memory_sp_merge.run, dirigido por el SpSpec del SP) y su mismo contrato ok/message/insertados/actualizados/afectados.
Catalogos de apoyo FICTICIOS (los de in_memory_home_loan_param_repository). Atomico: la tabla solo cambia si el SP devuelve ok."""
import json
from typing import Dict, List, Optional

from infrastructure.repositories import in_memory_sp_merge
from infrastructure.repositories.in_memory_home_loan_param_repository import (
    SEED_CATALOGS, SEED_LINEAS, SEED_PLAZOS, SEED_SEGMENTOS, _now)


class InMemoryVivBulkDb:
    def __init__(self, spec, grids: Dict[str, List[str]], clock=_now, plazos: Optional[dict] = None):
        self.spec = spec
        self.grids = {k.strip().upper(): list(v) for k, v in grids.items()}
        self.clock = clock
        self.catalogs = dict({k: list(v) for k, v in SEED_CATALOGS.items()}, segmentos=list(SEED_SEGMENTOS), lineas=list(SEED_LINEAS))
        self.plazos = {k: list(v) for k, v in (SEED_PLAZOS if plazos is None else plazos).items()}
        self.table: list = []
        self.calls: list = []

    def fetch_all(self, sql, params=None):
        if "TBL_CONF_GRID" not in sql:
            raise ValueError("consulta no soportada por el doble")
        columns = self.grids.get(str((params or {}).get("str_id", "")).strip().upper())
        return [(json.dumps(columns, ensure_ascii=False),)] if columns is not None else []

    def execute_sp(self, procedure_name, params):
        if procedure_name != self.spec.sp:
            raise ValueError(f"procedimiento desconocido: {procedure_name}")
        self.calls.append((procedure_name, dict(params)))
        result, new = in_memory_sp_merge.run(self.spec, params["items_json"], bool(params.get("truncate", 0)), catalogs=self.catalogs,
                                             plazos=self.plazos, table=self.table, now=self.clock())
        if result.ok:
            self.table = new
        return {"ok": int(result.ok), "message": result.message, "insertados": result.insertados, "actualizados": result.actualizados, "afectados": result.afectados}
