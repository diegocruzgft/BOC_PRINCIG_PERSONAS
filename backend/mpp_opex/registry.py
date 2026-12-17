"""Registro del tipo de parametro (equivalente al registro de tipos del backend real) y fabrica del repositorio."""
from . import config
from .load_opex_vivienda_use_case import LoadOpexViviendaUseCase
from .query_use_cases import GetAuditUseCase, GetParamsUseCase

LOAD_USE_CASES = {config.PARAM_TYPE: LoadOpexViviendaUseCase}
GET_USE_CASES = {config.PARAM_TYPE: GetParamsUseCase}
AUDIT_USE_CASES = {config.PARAM_TYPE: GetAuditUseCase}


def build_repository():
    """SANDBOX_REPOSITORY=memory (por defecto) | sql."""
    if config.env("SANDBOX_REPOSITORY", "memory") == "sql":
        from .adapters.sql_server import SqlServerOpexViviendaRepository
        return SqlServerOpexViviendaRepository()
    from .adapters.in_memory import InMemoryOpexViviendaRepository
    return InMemoryOpexViviendaRepository()
