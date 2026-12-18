"""Apoyo de las pruebas del cargue por plantilla_backend_cargue (HU-VIV_018 y HU-VIV_020): base de datos simulada que
expone fetch_all / execute_sp, como el `db` del GenericBulkRepository. El SP de RP Actual lo reproduce el doble
existente in_memory_sp_merge_viv_tasas_rntb_pnd_ct (mismos pasos, mensajes y contrato ok/message)."""
import json
from datetime import datetime

import support as s  # noqa: F401  (configura sys.path)
from infrastructure.repositories import in_memory_sp_merge_viv_tasas_rntb_pnd_ct as sp
from infrastructure.repositories.in_memory_current_weighted_profitability_home_loan_repository import SEED_CLUSTERS, SEED_RANGOS_CLUSTER
from infrastructure.repositories.in_memory_opex_home_loan_repository import SEED_LINEAS, SEED_SEGMENTOS

RP_COLUMNS = ["Segmento", "Línea", "Rango_inferior_RP_actual", "Clúster", "Rango_cluster", "Piso_RP_actual", "Techo_RP_actual",
              "Parametro_ponderacion_portafolio_actual", "Parametro_ponderacion_portafolio_nuevo"]
OPEX_COLUMNS = ["Segmento", "Línea", "Rango_plazo_inferior", "Rango_monto_inferior", "OPEX_EA"]


class FakeDb:
    """fetch_all responde TBL_CONF_GRID desde `grid`; execute_sp guarda las llamadas y responde con `responder`
    (por defecto una fila ok). `sql_calls` guarda (sql, params) de cada consulta."""

    def __init__(self, grid=None, responder=None):
        self.grid = dict(grid or {})
        self.sql_calls, self.sp_calls = [], []
        self.responder = responder or (lambda name, params: {"ok": True, "message": None, "insertados": len(json.loads(params["items_json"])), "actualizados": 0, "afectados": len(json.loads(params["items_json"]))})

    def fetch_all(self, sql, params=None):
        self.sql_calls.append((sql, params))
        if "TBL_CONF_GRID" in sql:
            grid = {k.strip().upper(): value for k, value in self.grid.items()}   # UPPER(LTRIM(RTRIM(STR_ID))) = :str_id
            return [(grid[params["str_id"]],)] if params["str_id"] in grid else []
        raise AssertionError("consulta no esperada: " + sql)

    def execute_sp(self, procedure_name, params):
        self.sp_calls.append((procedure_name, params))
        return self.responder(procedure_name, params)


class RpActualSpDb(FakeDb):
    """FakeDb cuyo SP es el doble del SP real de RP Actual (catalogos ficticios del sandbox, reemplazo con truncate)."""

    def __init__(self, grid):
        super().__init__(grid)
        self.table = []

    def execute_sp(self, procedure_name, params):
        self.sp_calls.append((procedure_name, params))
        result, new = sp.run(params["items_json"], bool(params["truncate"]), segmentos=SEED_SEGMENTOS, lineas=SEED_LINEAS, clusters=SEED_CLUSTERS,
                             rangos_cluster=SEED_RANGOS_CLUSTER, table=self.table, now=datetime(2026, 12, 18, 10, 0, 0))
        if result.ok:
            self.table = new
        return {"ok": result.ok, "message": result.message, "insertados": result.insertados, "actualizados": result.actualizados, "afectados": result.afectados}
