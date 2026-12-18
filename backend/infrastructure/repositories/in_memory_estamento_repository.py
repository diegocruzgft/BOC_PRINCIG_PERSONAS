"""Doble de pruebas en memoria de EstamentoRepository (sandbox y pruebas). Misma interfaz, sin base de datos.
Datos FICTICIOS iguales a los de db/sql/11_tbl_estamentos.sql (12 estamentos; ids 1,2 usados en la tabla de aprobacion de
establecimiento y 2,3 en la de especiales)."""
from infrastructure.repositories.estamento_repository import USAGE_TABLES, EstamentoRepository
from infrastructure.repositories.in_memory_crud_parameters_repository import InMemoryCrudParametersRepository


class InMemoryEstamentoRepository(InMemoryCrudParametersRepository, EstamentoRepository):
    SEED = tuple("ESTAMENTO FICTICIO %s" % c for c in "ABCDEFGHIJKL")

    def _init_data(self):
        super()._init_data()
        # uso por tabla de aprobacion: {nombre_tabla: set(ids)}. Solo sandbox; en la base real son las tablas reales.
        self.usage = {t.split(".")[-1]: set() for t in USAGE_TABLES}
        if self._seed_default:
            self.usage["TBL_APROB_ESTABLECIMIENTO"] = {1, 2}
            self.usage["TBL_APROB_ESTAMENTO_ESPECIALES"] = {2, 3}

    def count_usage(self, id_):
        return sum(1 for ids in self.usage.values() if id_ in ids)
