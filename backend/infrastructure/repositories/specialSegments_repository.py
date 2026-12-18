"""SpecialSegmentsRepository (TO_114): acceso a datos SQL Server de Tasas segmentos especiales. SOLO accede a datos: no valida negocio
(lo hace el SP; la estructura del Excel es del caso de uso) y no conoce HTTP ni casos de uso. Devuelve entidades de dominio. ESCRITO Y NO EJECUTADO.
Consultas parametrizadas; mapeo EXPLICITO columna fisica -> atributo (_COLUMNS). Metodos: get_all y bulk_upsert (llama
ADMMPP_PR.SP_MERGE_TASAS_SEG_ESPECIALES por GenericBulkRepository.bulk_execute_sp con @items_json y @truncate e interpreta la fila
ok/message/insertados/actualizados/afectados; los catalogos los valida el SP, pasos 6 a 8). get_columns_excel viene de GenericBulkRepository.
Nombre de archivo reutilizado del real (specialSegments_repository.py): ver docs/CAMBIOS_POR_CAPA.md para el cambio a aplicar alli.
El doble de pruebas en memoria (in_memory_special_segments_repository.py) implementa esta misma interfaz."""
from typing import Any, Dict, List, Tuple

import config
from domain.entities.parameters_administration.sp_load_result import SpLoadResult
from domain.entities.parameters_administration.special_segments import SpecialSegments
from domain.exceptions import RepositoryError
from infrastructure import database
from infrastructure.repositories.generic_bulk_repository import GenericBulkRepository

# Mapeo explicito (columna fisica -> atributo del dominio), en el orden del SELECT
_COLUMNS = (("STR_SEGMENTO_ESPECIAL", "segmento_especial"), ("STR_SEGMENTO", "segmento"), ("STR_DESTINO", "destino"),
            ("STR_SEGURO_CUOTA_PROTEGIDA", "seguro_cuota_protegida"), ("STR_SEGURO_VIVE_LA_VIDA", "seguro_vive_la_vida"),
            ("NUM_TASA_ESPECIAL_MV", "tasa_especial_mv"), ("STR_FECHA_VIGENCIA", "fecha_vigencia"), ("STR_ESTADO", "estado"),
            ("DTM_FECHA_CARGUE", "fecha_cargue"), ("STR_USUARIO_CARGUE", "usuario_cargue"))
_PHYSICAL = dict((attr, col) for col, attr in _COLUMNS)
# criterio 4: orden ascendente por los 5 campos (se aplica aqui: la vista no ordena)
ORDER = "ORDER BY " + ", ".join("%s ASC" % _PHYSICAL[f] for f in config.SPECIAL_SEGMENTS_SORT_FIELDS)


class SpecialSegmentsRepository(GenericBulkRepository):
    def bulk_upsert(self, items: List[Dict[str, Any]], batch_size: int = 500) -> SpLoadResult:
        """Llama el SP con @truncate = 1 (borra todo antes de insertar, criterio 2, todo o nada). Devuelve ok/message/contadores del SP
        y las filas que habia antes (para la auditoria). Lanza RepositoryError si falla el acceso a la base (sin cambios)."""
        view = config.VIEWS_BY_PARAM_TYPE[config.SPECIAL_SEGMENTS]
        try:
            previous = self._all("SELECT COUNT(*) FROM %s" % view)[0][0]
            result = self.bulk_execute_sp(procedure_name="ADMMPP_PR.SP_MERGE_TASAS_SEG_ESPECIALES", items=items, batch_size=batch_size,
                                          parameter_name="items_json", max_payload_bytes=5_000_000, min_batch_size=50,
                                          extra_params={"truncate": 1})
        except RepositoryError:
            raise
        except Exception as exc:
            raise RepositoryError(str(exc))
        result.registros_anteriores = previous
        return result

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
