"""Guardas de texto de los SP de tablas administrables (SP_CRUD_*): el SQL no se ejecuta aqui (no hay SQL Server), asi que se
comprueba que el mensaje de duplicado del SP y el del doble en memoria son el mismo texto, que no queda la marca 'por alinear'
y que el repositorio extrae el mensaje del error que lanza el SP."""
import os
import unittest

import admin_support as a
from domain.exceptions import DuplicateKeyError
from infrastructure.repositories.estamento_repository import EstamentoRepository
from infrastructure.repositories.home_loan_insurance_repository import HomeLoanInsuranceRepository

SQL = os.path.join(a.ROOT, "db", "sql")


def read(name):
    with open(os.path.join(SQL, name), encoding="utf-8") as f:
        return f.read()


class FakeCursor:
    def __init__(self, error):
        self.error = error

    def execute(self, *args):
        raise self.error


class FakeConnection:
    def __init__(self, error):
        self.error = error

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def cursor(self):
        return FakeCursor(self.error)


class SpCrudContractTest(unittest.TestCase):
    def test_mensajes_del_sp_y_del_doble_son_el_mismo_texto(self):
        self.assertEqual(EstamentoRepository.DUP_MESSAGE, "el registro que se intenta crear ya se encuentra incluido dentro del parámetro")
        self.assertIn(EstamentoRepository.DUP_MESSAGE, read("13_sp_crud_estamentos.sql"))
        self.assertEqual(HomeLoanInsuranceRepository.DUP_MESSAGE, "El seguro {desc} ya existe.")
        self.assertIn("N'El seguro ', LTRIM(RTRIM(@DESCRIPCION)), N' ya existe.'", read("16_sp_crud_viv_seguros.sql"))

    def test_sp_sin_marca_por_alinear_ni_codigo_viejo(self):
        for name in ("13_sp_crud_estamentos.sql", "16_sp_crud_viv_seguros.sql"):
            sql = read(name)
            self.assertNotIn("por alinear", sql, name)
            self.assertNotIn("ERR_DUPLICADO", sql, name)
            self.assertIn("THROW 50011, @msg_duplicado, 1;", sql, name)
            self.assertIn("SET NOCOUNT ON; SET XACT_ABORT ON;", sql, name)
            self.assertIn("ROLLBACK", sql, name)

    def test_el_repositorio_propaga_el_mensaje_del_sp(self):
        error = Exception("('42000', '[42000] [Microsoft][ODBC Driver 18 for SQL Server][SQL Server]El seguro X ya existe. (50011) (SQLExecDirectW)')")
        repo = HomeLoanInsuranceRepository(connect=lambda: FakeConnection(error))
        entity = HomeLoanInsuranceRepository.ENTITY(id=None, descripcion="X", descripcion_llave="x", estado=True)
        with self.assertRaises(DuplicateKeyError) as ctx:
            repo.create(entity, "ana")
        self.assertEqual(str(ctx.exception), "El seguro X ya existe.")


if __name__ == "__main__":
    unittest.main()
