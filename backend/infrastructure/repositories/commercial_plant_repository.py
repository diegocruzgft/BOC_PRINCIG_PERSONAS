"""CommercialPlantRepository (TO_116): acceso a datos SQL Server de Planta comercial. SOLO accede a datos: la validacion de Codigo
duplicado es del caso de uso (LoadCommercialPlantUseCase), no de este repositorio ni del SP. ESCRITO Y NO EJECUTADO.
Consultas parametrizadas; mapeo EXPLICITO columna fisica -> atributo (_COLUMNS). Metodos: get_all, replace_all
(llama ADMMPP_PR.SP_MERGE_PLANTA_COMERCIAL: reemplazo total en una transaccion).
Nombre de archivo reutilizado del real (commercial_plant_repository.py): ver docs/CAMBIOS_POR_CAPA.md para el cambio a aplicar alli.
El doble de pruebas en memoria (in_memory_commercial_plant_repository.py) implementa esta misma interfaz."""
import json
from datetime import datetime
from typing import List, Tuple

import config
from domain.entities.parameters_administration.commercial_plant import CommercialPlant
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

    def replace_all(self, records: List[CommercialPlant], user: str) -> Tuple[int, datetime]:
        """Reemplazo TOTAL en una sola transaccion (SP). -> (registros reemplazados, fecha de cargue UTC).
        Lanza RepositoryError sin dejar cambios."""
        payload = json.dumps([{_PHYSICAL[attr]: getattr(r, attr) for attr in config.COMMERCIAL_PLANT_FIELDS} for r in records])
        try:
            with self._connect() as cn:
                row = cn.cursor().execute("EXEC ADMMPP_PR.SP_MERGE_PLANTA_COMERCIAL @JSON=?, @USUARIO=?", (payload, user)).fetchone()
            return row[1], row[2]
        except Exception as exc:  # el SP hizo ROLLBACK
            raise RepositoryError(str(exc))

    def get_all(self, page: int, page_size: int) -> Tuple[List[CommercialPlant], int]:
        """Orden de la HU (zona comercial ascendente), paginado. -> (entidades, total)."""
        view = config.VIEWS_BY_PARAM_TYPE[config.COMMERCIAL_PLANT]
        total = self._all("SELECT COUNT(*) FROM %s" % view)[0][0]
        cols = ", ".join(col for col, _ in _COLUMNS)
        rows = self._all("SELECT %s FROM %s %s OFFSET ? ROWS FETCH NEXT ? ROWS ONLY" % (cols, view, ORDER),
                         ((page - 1) * page_size, page_size))
        return [CommercialPlant(**{attr: r[i] for i, (_, attr) in enumerate(_COLUMNS)}) for r in rows], total
