"""Raiz de composicion: unico lugar que elige la implementacion de los repositorios (no es una capa).
SANDBOX_REPOSITORY=memory (por defecto, dobles de pruebas) | sql (repositorios sobre SQL Server).
build_repositories() -> {serviceType: repositorio}; los parametros genericos se configuran aqui con su entidad y sus columnas."""
import config
from domain.entities.currentDepositsPercentageAv import CurrentDepositsPercentageAv
from domain.entities.parameters_administration.special_segment import SpecialSegment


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
    special = dict(source=config.SPECIAL_SEGMENTS_VIEW, entity=SpecialSegment, columns=config.SPECIAL_SEGMENTS_COLUMNS,
                   default_order=config.SPECIAL_SEGMENTS_ORDER)
    if config.env("SANDBOX_REPOSITORY", "memory") == "sql":
        from infrastructure.repositories.generic_crud_parameters_repository import GenericCrudParametersRepository
        from infrastructure.repositories.generic_single_table_repository import GenericSingleTableRepository
        deposits_repo = GenericSingleTableRepository(table=config.DEPOSITS_TABLE, **deposits)
        special_repo = GenericCrudParametersRepository(**special)
    else:
        from infrastructure.repositories.in_memory_generic_crud_parameters_repository import InMemoryGenericCrudParametersRepository
        from infrastructure.repositories.in_memory_generic_single_table_repository import InMemoryGenericSingleTableRepository
        deposits_repo = InMemoryGenericSingleTableRepository(table=config.DEPOSITS_TABLE, **deposits)
        special_repo = InMemoryGenericCrudParametersRepository(seed=[SpecialSegment(d) for d in config.SPECIAL_SEGMENTS_SEED], **special)
    return {config.PARAM_TYPE: opex_repository or build_repository(), config.DEPOSITS_PARAM_TYPE: deposits_repo,
            config.SPECIAL_SEGMENTS_PARAM_TYPE: special_repo, config.SPECIAL_SEGMENTS_CATALOG_TYPE: special_repo}
