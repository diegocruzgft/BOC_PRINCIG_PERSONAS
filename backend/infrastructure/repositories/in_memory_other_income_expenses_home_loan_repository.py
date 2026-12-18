"""Doble de pruebas del OtherIncomeExpensesHomeLoanRepository: base simulada en memoria (ver in_memory_home_loan_param_repository.py).
No es una capa nueva: es el mismo repositorio con almacenamiento en memoria."""
from infrastructure.repositories.in_memory_home_loan_param_repository import InMemoryHomeLoanParamRepository
from infrastructure.repositories.other_income_expenses_home_loan_repository import OtherIncomeExpensesHomeLoanRepository


class InMemoryOtherIncomeExpensesHomeLoanRepository(InMemoryHomeLoanParamRepository, OtherIncomeExpensesHomeLoanRepository):
    pass
