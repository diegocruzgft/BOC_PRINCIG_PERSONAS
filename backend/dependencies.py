"""Raiz de composicion: unico lugar que elige la implementacion del repositorio (no es una capa).
SANDBOX_REPOSITORY=memory (por defecto, doble de pruebas) | sql (VivOpexGridRepository sobre SQL Server)."""
import config


def build_repository():
    if config.env("SANDBOX_REPOSITORY", "memory") == "sql":
        from infrastructure.repositories.viv_opex_grid_repository import VivOpexGridRepository
        return VivOpexGridRepository()
    from infrastructure.repositories.in_memory_viv_opex_repository import InMemoryVivOpexRepository
    return InMemoryVivOpexRepository()


def build_repositories():
    """Un repositorio por tipo de parametro: {paramType: repositorio}. Cada tipo tiene su tabla, vista y SP."""
    if config.env("SANDBOX_REPOSITORY", "memory") == "sql":
        from infrastructure.repositories.current_weighted_profitability_home_loan_repository import CurrentWeightedProfitabilityHomeLoanRepository
        cwp = CurrentWeightedProfitabilityHomeLoanRepository()
    else:
        from infrastructure.repositories.in_memory_current_weighted_profitability_home_loan_repository import \
            InMemoryCurrentWeightedProfitabilityHomeLoanRepository
        cwp = InMemoryCurrentWeightedProfitabilityHomeLoanRepository()
    return {config.PARAM_TYPE: build_repository(), config.CWP_PARAM_TYPE: cwp}
