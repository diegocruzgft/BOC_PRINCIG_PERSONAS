"""Registro de tipos de parametro (equivalente a application/registry/param_types_registry.py del backend real) y fabrica
del repositorio. Todo sale de specs.SPECS: un parametro nuevo se registra anadiendo su spec."""
from .load_param_use_case import LoadParamUseCase
from .query_use_cases import GetAuditUseCase, GetParamsUseCase
from .specs import SPECS

# paramType -> fabrica(repositorio) -> caso de uso con .execute(...)
LOAD_USE_CASES = {pt: (lambda repo, spec=spec: LoadParamUseCase(repo, spec)) for pt, spec in SPECS.items()}
GET_USE_CASES = {pt: (lambda repo, spec=spec: GetParamsUseCase(repo, spec)) for pt, spec in SPECS.items()}
AUDIT_USE_CASES = {pt: (lambda repo, spec=spec: GetAuditUseCase(repo, spec)) for pt, spec in SPECS.items()}


def build_repository():
    """SANDBOX_REPOSITORY=memory (por defecto) | sql."""
    from . import config
    if config.env("SANDBOX_REPOSITORY", "memory") == "sql":
        from .adapters.sql_server import SqlServerParamRepository
        return SqlServerParamRepository()
    from .adapters.in_memory import InMemoryParamRepository
    return InMemoryParamRepository()
