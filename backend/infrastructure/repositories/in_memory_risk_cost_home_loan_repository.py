"""Doble de pruebas del RiskCostHomeLoanRepository: base simulada en memoria (ver in_memory_home_loan_param_repository.py).
No es una capa nueva: es el mismo repositorio con almacenamiento en memoria."""
from infrastructure.repositories.in_memory_home_loan_param_repository import InMemoryHomeLoanParamRepository
from infrastructure.repositories.risk_cost_home_loan_repository import RiskCostHomeLoanRepository


class InMemoryRiskCostHomeLoanRepository(InMemoryHomeLoanParamRepository, RiskCostHomeLoanRepository):
    pass
