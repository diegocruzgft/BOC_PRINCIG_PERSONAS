"""Doble de pruebas en memoria de HomeLoanInsuranceRepository (sandbox y pruebas). Misma interfaz, sin base de datos.
Datos FICTICIOS iguales a los de db/sql/14_tbl_viv_seguros.sql (11 seguros, el ultimo Inactivo). Como el SP, rechaza el borrado."""
from infrastructure.repositories.home_loan_insurance_repository import HomeLoanInsuranceRepository
from infrastructure.repositories.in_memory_crud_parameters_repository import InMemoryCrudParametersRepository


class InMemoryHomeLoanInsuranceRepository(InMemoryCrudParametersRepository, HomeLoanInsuranceRepository):
    SEED = tuple("SEGURO FICTICIO %s" % c for c in "ABCDEFGHIJK")
    SEED_INACTIVE = ("SEGURO FICTICIO K",)   # uno Inactivo para ver que el catalogo no lo ofrece
    DELETABLE = False

    def _init_data(self):
        super()._init_data()
        self.dependents = []  # filas de tablas hijas (Tipo Seguro de VIV_024); solo para verificar que se conservan
