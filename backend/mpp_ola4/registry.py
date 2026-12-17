"""Registro de tipos de parametro de la Ola 4 y fabrica del repositorio."""
from . import config
from .query_use_cases import GetSpecialSegmentsUseCase
from .special_segments import LoadSpecialSegmentsUseCase

LOAD_USE_CASES = {"special_segments": LoadSpecialSegmentsUseCase}
GET_USE_CASES = {"special_segments": GetSpecialSegmentsUseCase}


def build_repository():
    from .adapters.in_memory import InMemoryOla4Repository
    return InMemoryOla4Repository()
