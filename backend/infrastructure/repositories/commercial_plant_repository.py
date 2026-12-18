"""CommercialPlantRepository (TO_116): acceso a datos SQL Server de Planta comercial. SOLO accede a datos: el rechazo de Codigo
duplicado lo hace el SP (mensaje real "El archivo contiene códigos comerciales duplicados."); este repositorio lo devuelve tal cual.
ESCRITO Y NO EJECUTADO. Consultas parametrizadas; mapeo EXPLICITO columna fisica -> atributo (_COLUMNS). Metodos: get_all y merge
(llama ADMMPP_PR.SP_MERGE_PLANTA_COMERCIAL, sustituto de sandbox de SP_INSERT_PLANTA_COMERCIAL, con @items_json y @truncate e
interpreta la fila ok/message/insertados/actualizados/afectados).
Nombre de archivo reutilizado del real (commercial_plant_repository.py): ver docs/CAMBIOS_POR_CAPA.md para el cambio a aplicar alli.
El doble de pruebas en memoria (in_memory_commercial_plant_repository.py) implementa esta misma interfaz."""
from typing import List, Tuple

import config
from domain.entities.parameters_administration.commercial_plant import CommercialPlant
from domain.entities.parameters_administration.sp_load_result import SpLoadResult
from domain.exceptions import RepositoryError
from infrastructure import database

# Mapeo explicito (columna fisica -> atributo del dominio), en el orden de las columnas del Excel (S116-2) y luego el sello de cargue
_COLUMNS = (("STR_CODIGO", "codigo"), ("STR_USUARIO_COMERCIAL_ORIGINDR", "usuario_comercial_originador"),
            ("STR_ZONA_COMERCIAL", "zona_comercial"), ("DTM_FECHA_CARGUE", "fecha_cargue"), ("STR_USUARIO_CARGUE", "usuario_cargue"))
_PHYSICAL = dict((attr, col) for col, attr in _COLUMNS)
# criterio 2: Zona comercial ascendente; empates en orden de cargue (la vista no ordena)
ORDER = "ORDER BY STR_ZONA_COMERCIAL ASC, NUM_ID_PLANTA_COMERCIAL ASC"


class CommercialPlantRepository:
    def __init__(self, connect=None):
        self._connect = connect or database.connect

    def _all(self, sql, params=()):
        with self._connect() as cn:
            return cn.cursor().execute(sql, params).fetchall()

    def merge(self, items_json: str, truncate: bool) -> SpLoadResult:
        """Llama el SP: @truncate = 1 reemplaza todo, todo o nada. Devuelve ok/message/contadores del SP y las filas que habia antes
        (para la auditoria). Lanza RepositoryError si falla el acceso a la base (sin cambios)."""
        view = config.VIEWS_BY_PARAM_TYPE[config.COMMERCIAL_PLANT]
        try:
            previous = self._all("SELECT COUNT(*) FROM %s" % view)[0][0]
            with self._connect() as cn:
                row = cn.cursor().execute("EXEC ADMMPP_PR.SP_MERGE_PLANTA_COMERCIAL @items_json=?, @truncate=?",
                                          (items_json, 1 if truncate else 0)).fetchone()
        except Exception as exc:
            raise RepositoryError(str(exc))
        return SpLoadResult(bool(row[0]), row[1], row[2], row[3], row[4], previous)

    def get_all(self, page: int, page_size: int) -> Tuple[List[CommercialPlant], int]:
        """Orden de la HU (zona comercial ascendente), paginado. -> (entidades, total)."""
        view = config.VIEWS_BY_PARAM_TYPE[config.COMMERCIAL_PLANT]
        total = self._all("SELECT COUNT(*) FROM %s" % view)[0][0]
        cols = ", ".join(col for col, _ in _COLUMNS)
        rows = self._all("SELECT %s FROM %s %s OFFSET ? ROWS FETCH NEXT ? ROWS ONLY" % (cols, view, ORDER),
                         ((page - 1) * page_size, page_size))
        return [CommercialPlant(**{attr: r[i] for i, (_, attr) in enumerate(_COLUMNS)}) for r in rows], total
