"""Doble de pruebas del SpecialSegmentsRepository: base simulada en memoria del sandbox local y de las pruebas. Misma interfaz que
specialSegments_repository.py (no es una capa nueva). Catalogos FICTICIOS iguales a db/sql_ola4/10_apoyo_ola4.sql y 01_tablas_apoyo.sql.
bulk_upsert() ejecuta el doble del SP (in_memory_sp_merge_tasas_seg_especiales.py): mismos pasos, mensajes y contrato que el SQL. La tabla se
reemplaza de una vez y solo si el SP devuelve ok (atomico)."""
import json
import threading
from dataclasses import replace
from datetime import datetime, timezone

import config
from domain.entities.parameters_administration.sp_load_result import SpLoadResult
from domain.entities.parameters_administration.special_segments import SpecialSegments, SpecialSegmentsCatalogs
from domain.exceptions import RepositoryError
from infrastructure.repositories import in_memory_sp_merge_tasas_seg_especiales as sp
from infrastructure.repositories.specialSegments_repository import SpecialSegmentsRepository

SEED_SEGMENTOS_ESPECIALES = ["SEG_ESPECIAL_FICTICIO_1", "SEG_ESPECIAL_FICTICIO_2"]
SEED_SEGMENTOS = ["SEG_FICTICIO_A", "SEG_FICTICIO_B", "SEG_FICTICIO_C"]
SEED_DESTINOS = ["DESTINO_FICTICIO_1", "DESTINO_FICTICIO_2", "DESTINO_FICTICIO_3"]
_TABLE_ATTRS = ("segmento_especial", "segmento", "destino", "seguro_cuota_protegida", "seguro_vive_la_vida", "tasa_especial_mv",
                "fecha_vigencia", "estado", "fecha_cargue", "usuario_cargue")


def _now():
    return datetime.now(timezone.utc).replace(microsecond=0, tzinfo=None)  # UTC sin zona, como DATETIME2


class InMemorySpecialSegmentsRepository(SpecialSegmentsRepository):
    def __init__(self, catalogs=None, clock=_now):
        # tablas de catalogo que lee el SP (solo las usa el doble)
        self.catalogs = catalogs or SpecialSegmentsCatalogs(list(SEED_SEGMENTOS_ESPECIALES), list(SEED_SEGMENTOS), list(SEED_DESTINOS))
        self.clock = clock  # SYSDATETIME() del SP cuando el JSON no trae ProcessedDate
        self._data = []
        self._lock = threading.Lock()
        self.fail_on_replace = False  # solo para pruebas: simula una caida a mitad del cargue

    def reset(self):
        with self._lock:
            self._data = []

    def get_columns_excel(self, str_id):
        """Doble de ADMMPP.TBL_CONF_GRID: las columnas de la HU (config.CONFIG_JSON_SPECIAL_SEGMENTS), igual que el script
        db/sql_ola4/14_conf_grid_ola4.sql. Falla con ValueError si el STR_ID no es el de la HU, como el repositorio SQL."""
        if str_id.strip().upper() != config.GRID_ID_SPECIAL_SEGMENTS.upper():
            raise ValueError(f"No existe configuración de columnas Excel para '{str_id.strip().upper()}'.")
        return list(config.CONFIG_JSON_SPECIAL_SEGMENTS["VALID_COLUMNS"])

    def bulk_upsert(self, items, batch_size=500):
        with self._lock:
            table = [{a: getattr(r, a) for a in _TABLE_ATTRS} for r in self._data]
            c = self.catalogs
            result, new = sp.run(json.dumps(items, ensure_ascii=False), True, segmentos_especiales=c.segmentos_especiales, segmentos=c.segmentos,
                                 destinos=c.destinos, table=table, now=self.clock())
            result.registros_anteriores = len(self._data)
            if not result.ok:
                return result
            if self.fail_on_replace:
                raise RepositoryError("fallo simulado")  # antes de tocar _data: todo o nada
            self._data = [SpecialSegments(**row) for row in new]
            return result

    def get_all(self, filters, page, page_size):
        with self._lock:
            rows = list(self._data)
        for f in config.SPECIAL_SEGMENTS_SORT_FIELDS:
            if filters.get(f):
                rows = [r for r in rows if filters[f].casefold() in str(getattr(r, f)).casefold()]
        # sorted() es estable: con llaves iguales se conserva el orden de cargue
        rows = sorted(rows, key=lambda r: tuple(str(getattr(r, f)).casefold() for f in config.SPECIAL_SEGMENTS_SORT_FIELDS))
        start = (page - 1) * page_size
        return [replace(r) for r in rows[start:start + page_size]], len(rows)
