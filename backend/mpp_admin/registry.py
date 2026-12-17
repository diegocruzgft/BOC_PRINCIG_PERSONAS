"""Registro de tablas administrables (equivalente a param_types_registry del backend real) y fabrica de repositorios."""
from . import config


def build_repositories():
    """SANDBOX_REPOSITORY=memory (por defecto) | sql. -> {table_key: repositorio}."""
    if config.env("SANDBOX_REPOSITORY", "memory") == "sql":
        from .adapters.sql_server import SqlServerAdminRepository
        return {k: SqlServerAdminRepository(spec) for k, spec in config.TABLES.items()}
    from .adapters.in_memory import InMemoryAdminRepository
    return {k: InMemoryAdminRepository(spec) for k, spec in config.TABLES.items()}
