"""Registro de tipos de parametro de la Ola 4 y fabrica del repositorio."""
from . import config
from .commercial_plant import LoadCommercialPlantUseCase
from .query_use_cases import GetCommercialPlantUseCase, GetSpecialSegmentsUseCase
from .special_segments import LoadSpecialSegmentsUseCase

LOAD_USE_CASES = {"special_segments": LoadSpecialSegmentsUseCase, "commercial_plant": LoadCommercialPlantUseCase}
GET_USE_CASES = {"special_segments": GetSpecialSegmentsUseCase, "commercial_plant": GetCommercialPlantUseCase}


def build_repository():
    from .adapters.in_memory import InMemoryOla4Repository
    return InMemoryOla4Repository(seed_history=True)  # el sandbox arranca con historico ficticio de TO_117
