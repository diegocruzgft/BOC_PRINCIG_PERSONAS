"""Registro del tipo de parametro (equivalente al registro de tipos del backend real) y fabrica del repositorio."""
from . import config
from .deposits_use_cases import GetLastDepositsUseCase, SaveDepositsUseCase
from .special_segments_use_cases import GetSpecialSegmentsCatalogUseCase, GetSpecialSegmentsUseCase
from .load_opex_vivienda_use_case import LoadOpexViviendaUseCase
from .query_use_cases import GetAuditUseCase, GetParamsUseCase

LOAD_USE_CASES = {config.PARAM_TYPE: LoadOpexViviendaUseCase}
GET_USE_CASES = {config.PARAM_TYPE: GetParamsUseCase, config.DEPOSITS_PARAM_TYPE: GetLastDepositsUseCase,
                 config.SPECIAL_SEGMENTS_PARAM_TYPE: GetSpecialSegmentsUseCase,
                 config.SPECIAL_SEGMENTS_CATALOG_TYPE: GetSpecialSegmentsCatalogUseCase}
SAVE_USE_CASES = {config.DEPOSITS_PARAM_TYPE: SaveDepositsUseCase}  # valor unico: guardado manual (no hay cargue Excel)
AUDIT_USE_CASES = {config.PARAM_TYPE: GetAuditUseCase}


def build_repository():
    """SANDBOX_REPOSITORY=memory (por defecto) | sql."""
    if config.env("SANDBOX_REPOSITORY", "memory") == "sql":
        from .adapters.sql_server import SqlServerOpexViviendaRepository
        return SqlServerOpexViviendaRepository()
    from .adapters.in_memory import InMemoryOpexViviendaRepository
    return InMemoryOpexViviendaRepository()


def build_repositories():
    """Un repositorio por tipo de parametro: {serviceType: repo}. SANDBOX_REPOSITORY=memory | sql."""
    if config.env("SANDBOX_REPOSITORY", "memory") == "sql":
        from .adapters.deposits import SqlServerDepositsRepository
        from .adapters.special_segments import SqlServerSpecialSegmentsRepository
        deposits, special = SqlServerDepositsRepository(), SqlServerSpecialSegmentsRepository()
    else:
        from .adapters.deposits import InMemoryDepositsRepository
        from .adapters.special_segments import InMemorySpecialSegmentsRepository
        deposits, special = InMemoryDepositsRepository(), InMemorySpecialSegmentsRepository()
    return {config.PARAM_TYPE: build_repository(), config.DEPOSITS_PARAM_TYPE: deposits,
            config.SPECIAL_SEGMENTS_PARAM_TYPE: special, config.SPECIAL_SEGMENTS_CATALOG_TYPE: special}
