"""Doble de pruebas del OpexHomeLoanRepository: base simulada en memoria (ver in_memory_home_loan_param_repository.py).
No es una capa nueva: es el mismo repositorio con almacenamiento en memoria."""
from infrastructure.repositories.in_memory_home_loan_param_repository import InMemoryHomeLoanParamRepository
from infrastructure.repositories.opex_home_loan_repository import OpexHomeLoanRepository


class InMemoryOpexHomeLoanRepository(InMemoryHomeLoanParamRepository, OpexHomeLoanRepository):
    pass
