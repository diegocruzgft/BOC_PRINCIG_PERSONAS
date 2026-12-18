"""Doble de pruebas del TargetProfitabilityHomeLoanRepository: base simulada en memoria (ver in_memory_home_loan_param_repository.py).
No es una capa nueva: es el mismo repositorio con almacenamiento en memoria."""
from infrastructure.repositories.in_memory_home_loan_param_repository import InMemoryHomeLoanParamRepository
from infrastructure.repositories.target_profitability_home_loan_repository import TargetProfitabilityHomeLoanRepository


class InMemoryTargetProfitabilityHomeLoanRepository(InMemoryHomeLoanParamRepository, TargetProfitabilityHomeLoanRepository):
    pass
