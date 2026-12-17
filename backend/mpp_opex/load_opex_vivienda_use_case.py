"""Caso de uso de cargue masivo OPEX Vivienda (HU VIV_018). Desde la Ola 2 es el caso de uso generico parametrizado con el
spec `opex_vivienda`; se conserva el nombre del piloto."""
from .load_param_use_case import LoadParamUseCase
from .specs import OPEX_VIVIENDA


class LoadOpexViviendaUseCase(LoadParamUseCase):
    def __init__(self, repository):
        super().__init__(repository, OPEX_VIVIENDA)
