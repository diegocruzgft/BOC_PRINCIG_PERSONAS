"""Raiz de composicion: unico lugar que elige la implementacion de los repositorios (no es una capa).
SANDBOX_REPOSITORY=memory (por defecto, dobles de pruebas) | sql (repositorios sobre SQL Server).
build_repositories() -> {serviceType: repositorio}; los parametros genericos se configuran aqui con su entidad y sus columnas."""
import config
from domain.entities.currentDepositsPercentageAv import CurrentDepositsPercentageAv


def build_repository():
    if config.env("SANDBOX_REPOSITORY", "memory") == "sql":
        from infrastructure.repositories.opex_home_loan_repository import OpexHomeLoanRepository
        return OpexHomeLoanRepository()
    from infrastructure.repositories.in_memory_opex_home_loan_repository import InMemoryOpexHomeLoanRepository
    return InMemoryOpexHomeLoanRepository()


def build_repositories(opex_repository=None):
    """Un repositorio por tipo de parametro. opex_repository: permite inyectar el de OPEX Vivienda (pruebas, runner)."""
    deposits = dict(source=config.DEPOSITS_VIEW, entity=CurrentDepositsPercentageAv, columns=config.DEPOSITS_COLUMNS,
                    default_order=("id",), order_attr="id", insert_attrs=("valor", "usuario_cargue"))
    if config.env("SANDBOX_REPOSITORY", "memory") == "sql":
        from infrastructure.repositories.generic_single_table_repository import GenericSingleTableRepository
        deposits_repo = GenericSingleTableRepository(table=config.DEPOSITS_TABLE, **deposits)
    else:
        from infrastructure.repositories.in_memory_generic_single_table_repository import InMemoryGenericSingleTableRepository
        deposits_repo = InMemoryGenericSingleTableRepository(table=config.DEPOSITS_TABLE, **deposits)
    return {config.PARAM_TYPE: opex_repository or build_repository(), config.DEPOSITS_PARAM_TYPE: deposits_repo}
