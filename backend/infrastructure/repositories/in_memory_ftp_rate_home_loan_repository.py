"""Doble de pruebas del FtpRateHomeLoanRepository: base simulada en memoria (ver in_memory_home_loan_param_repository.py).
No es una capa nueva: es el mismo repositorio con almacenamiento en memoria."""
from infrastructure.repositories.in_memory_home_loan_param_repository import InMemoryHomeLoanParamRepository
from infrastructure.repositories.ftp_rate_home_loan_repository import FtpRateHomeLoanRepository


class InMemoryFtpRateHomeLoanRepository(InMemoryHomeLoanParamRepository, FtpRateHomeLoanRepository):
    pass
