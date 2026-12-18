"""SpecialSegmentsRepository (TO_114): acceso a datos SQL Server de Tasas segmentos especiales. SOLO accede a datos: no valida negocio
(eso es del caso de uso) y no conoce HTTP ni casos de uso. Devuelve entidades de dominio. ESCRITO Y NO EJECUTADO.
Consultas parametrizadas; mapeo EXPLICITO columna fisica -> atributo (_COLUMNS). Metodos: get_all, get_catalogs, replace_all
(llama ADMMPP_PR.SP_MERGE_TASAS_SEG_ESPECIALES: borrado total + insercion en una transaccion).
Nombre de archivo reutilizado del real (specialSegments_repository.py): ver docs/CAMBIOS_POR_CAPA.md para el cambio a aplicar alli.
El doble de pruebas en memoria (in_memory_special_segments_repository.py) implementa esta misma interfaz."""
import json
from datetime import datetime
from typing import List, Tuple

import config
from domain.entities.parameters_administration.special_segments import SpecialSegments, SpecialSegmentsCatalogs
from domain.exceptions import RepositoryError
from infrastructure import database

# Mapeo explicito (columna fisica -> atributo del dominio), en el orden del SELECT
_COLUMNS = (("STR_SEGMENTO_ESPECIAL", "segmento_especial"), ("STR_SEGMENTO", "segmento"), ("STR_DESTINO", "destino"),
            ("STR_SEGURO_CUOTA_PROTEGIDA", "seguro_cuota_protegida"), ("STR_SEGURO_VIVE_LA_VIDA", "seguro_vive_la_vida"),
            ("NUM_TASA_ESPECIAL_MV", "tasa_especial_mv"), ("STR_FECHA_VIGENCIA", "fecha_vigencia"), ("STR_ESTADO", "estado"),
            ("DTM_FECHA_CARGUE", "fecha_cargue"), ("STR_USUARIO_CARGUE", "usuario_cargue"))
_PHYSICAL = dict((attr, col) for col, attr in _COLUMNS)
# criterio 4: orden ascendente por los 5 campos (se aplica aqui: la vista no ordena)
ORDER = "ORDER BY " + ", ".join("%s ASC" % _PHYSICAL[f] for f in config.SPECIAL_SEGMENTS_SORT_FIELDS)


class SpecialSegmentsRepository:
    def __init__(self, connect=None):
        self._connect = connect or database.connect

    def _all(self, sql, params=()):
        with self._connect() as cn:
            return cn.cursor().execute(sql, params).fetchall()

    def get_catalogs(self) -> SpecialSegmentsCatalogs:
        names = lambda table: [r[0] for r in self._all("SELECT STR_NOMBRE FROM %s WHERE BLN_ACTIVO = 1" % table)]
        return SpecialSegmentsCatalogs(names("ADMMPP.TBL_SEGMENTOS_ESPECIALES"), names("ADMMPP.TBL_SEGMENTOS"),
                                       names("ADMMPP.TBL_DESTINOS"))

    def replace_all(self, records: List[SpecialSegments], user: str) -> Tuple[int, datetime]:
        """BORRA TODO y guarda los nuevos en una sola transaccion (SP). -> (registros reemplazados, fecha de cargue UTC).
        Lanza RepositoryError sin dejar cambios."""
        payload = json.dumps([{_PHYSICAL[attr]: (float(getattr(r, attr)) if attr == "tasa_especial_mv" else getattr(r, attr))
                               for attr in config.SPECIAL_SEGMENTS_FIELDS} for r in records])
        try:
            with self._connect() as cn:
                row = cn.cursor().execute("EXEC ADMMPP_PR.SP_MERGE_TASAS_SEG_ESPECIALES @JSON=?, @USUARIO=?",
                                          (payload, user)).fetchone()
            return row[1], row[2]
        except Exception as exc:  # el SP hizo ROLLBACK
            raise RepositoryError(str(exc))

    def get_all(self, filters: dict, page: int, page_size: int) -> Tuple[List[SpecialSegments], int]:
        """filters: dict de los 5 campos de filtro (None = sin filtro; 'contiene', sin distinguir mayusculas por la colacion).
        Orden ascendente de la HU y paginado. -> (entidades, total)."""
        view = config.VIEWS_BY_PARAM_TYPE[config.SPECIAL_SEGMENTS]
        where, params = [], []
        for f in config.SPECIAL_SEGMENTS_SORT_FIELDS:
            if filters.get(f):
                where.append("%s LIKE ? ESCAPE '\\'" % _PHYSICAL[f])
                params.append(database.like_pattern(filters[f]))
        w = (" WHERE " + " AND ".join(where)) if where else ""
        total = self._all("SELECT COUNT(*) FROM %s%s" % (view, w), params)[0][0]
        cols = ", ".join(col for col, _ in _COLUMNS)
        rows = self._all("SELECT %s FROM %s%s %s OFFSET ? ROWS FETCH NEXT ? ROWS ONLY" % (cols, view, w, ORDER),
                         params + [(page - 1) * page_size, page_size])
        return [SpecialSegments(**{attr: r[i] for i, (_, attr) in enumerate(_COLUMNS)}) for r in rows], total
