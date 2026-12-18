"""Raiz de composicion: unico lugar que elige la implementacion del repositorio (no es una capa).
SANDBOX_REPOSITORY=memory (por defecto, doble de pruebas) | sql (OpexHomeLoanRepository sobre SQL Server)."""
import config


def build_repository():
    if config.env("SANDBOX_REPOSITORY", "memory") == "sql":
        from infrastructure.repositories.opex_home_loan_repository import OpexHomeLoanRepository
        return OpexHomeLoanRepository()
    from infrastructure.repositories.in_memory_opex_home_loan_repository import InMemoryOpexHomeLoanRepository
    return InMemoryOpexHomeLoanRepository()


def admin_memory_classes():
    """Dobles en memoria por tabla administrable (sandbox y pruebas). Una linea por HU."""
    from infrastructure.repositories.in_memory_estamento_repository import InMemoryEstamentoRepository
    from infrastructure.repositories.in_memory_home_loan_insurance_repository import InMemoryHomeLoanInsuranceRepository
    return {"estamentos": InMemoryEstamentoRepository, "seguros_vivienda": InMemoryHomeLoanInsuranceRepository}


def admin_sql_classes():
    """Repositorios SQL Server por tabla administrable. Una linea por HU."""
    from infrastructure.repositories.estamento_repository import EstamentoRepository
    from infrastructure.repositories.home_loan_insurance_repository import HomeLoanInsuranceRepository
    return {"estamentos": EstamentoRepository, "seguros_vivienda": HomeLoanInsuranceRepository}


def build_admin_repositories():
    """Tablas administrables (TO_100, VIV_023). -> {table_key: repositorio}. Mismo criterio SANDBOX_REPOSITORY."""
    classes = admin_sql_classes() if config.env("SANDBOX_REPOSITORY", "memory") == "sql" else admin_memory_classes()
    return {key: cls() for key, cls in classes.items()}
