"""Registro del tipo de parametro (equivalente al registro de tipos del backend real) y fabrica del repositorio."""
from . import config
from . import rp_actual_config
from .load_rp_actual_use_case import LoadRpActualUseCase
from .rp_actual_queries import RpActualGetParamsUseCase
from .load_opex_vivienda_use_case import LoadOpexViviendaUseCase
from .query_use_cases import GetAuditUseCase, GetParamsUseCase

LOAD_USE_CASES = {config.PARAM_TYPE: LoadOpexViviendaUseCase, rp_actual_config.PARAM_TYPE: LoadRpActualUseCase}
GET_USE_CASES = {config.PARAM_TYPE: GetParamsUseCase, rp_actual_config.PARAM_TYPE: RpActualGetParamsUseCase}
AUDIT_USE_CASES = {config.PARAM_TYPE: GetAuditUseCase, rp_actual_config.PARAM_TYPE: GetAuditUseCase}


def build_repository():
    """SANDBOX_REPOSITORY=memory (por defecto) | sql."""
    if config.env("SANDBOX_REPOSITORY", "memory") == "sql":
        from .adapters.sql_server import SqlServerOpexViviendaRepository
        return SqlServerOpexViviendaRepository()
    from .adapters.in_memory import InMemoryOpexViviendaRepository
    return InMemoryOpexViviendaRepository()


def build_repositories():
    """Un repositorio por tipo de parametro: {paramType: repositorio}. Cada tipo tiene su tabla, vista y SP."""
    if config.env("SANDBOX_REPOSITORY", "memory") == "sql":
        from .adapters.sql_server_rp_actual import SqlServerRpActualRepository
        rp = SqlServerRpActualRepository()
    else:
        from .adapters.in_memory_rp_actual import InMemoryRpActualRepository
        rp = InMemoryRpActualRepository()
    return {config.PARAM_TYPE: build_repository(), rp_actual_config.PARAM_TYPE: rp}
