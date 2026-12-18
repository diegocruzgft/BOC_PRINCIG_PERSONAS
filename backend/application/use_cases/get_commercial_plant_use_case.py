"""Caso de uso de consulta de la grilla de Planta comercial (get-params, HU TO_116). Solo lectura. Sin SQL.
Criterio 2: orden por Zona comercial ascendente (lo aplica el repositorio); el orden de columnas no cambia (S116-2)."""
import dataclasses

import config
from infrastructure.repositories.commercial_plant_repository import CommercialPlantRepository
from infrastructure.repositories.file_load_control_repository import FileLoadControlRepository
from utils.parameters_helpers import iso, paged, parse_page


class GetCommercialPlantUseCase:
    def __init__(self, repository: CommercialPlantRepository, file_load_control: FileLoadControlRepository):
        self.repo = repository
        self.control = file_load_control

    def execute(self, query):
        page = parse_page(query.get("page"))
        rows, total = self.repo.get_all(page, config.PAGE_SIZE)
        items = [dict(dataclasses.asdict(r), fecha_cargue=iso(r.fecha_cargue)) for r in rows]
        last = self.control.get_last_load(config.COMMERCIAL_PLANT)
        out = paged(items, total, page, config.PAGE_SIZE)
        return dict(nombre=config.COMMERCIAL_PLANT_NAME, **out,
                    ultimo_cargue={"usuario": last.usuario, "fecha_hora": iso(last.fecha_hora)} if last else None)
