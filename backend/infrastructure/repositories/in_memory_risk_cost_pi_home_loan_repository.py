"""Doble de pruebas del RiskCostPiHomeLoanRepository: base simulada en memoria (ver in_memory_home_loan_param_repository.py).
No es una capa nueva: es el mismo repositorio con almacenamiento en memoria."""
from infrastructure.repositories.in_memory_home_loan_param_repository import InMemoryHomeLoanParamRepository
from infrastructure.repositories.risk_cost_pi_home_loan_repository import RiskCostPiHomeLoanRepository


class InMemoryRiskCostPiHomeLoanRepository(InMemoryHomeLoanParamRepository, RiskCostPiHomeLoanRepository):
    pass
