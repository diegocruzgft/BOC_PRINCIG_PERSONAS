"""HU VIV_018: load-params con el tipo OPEX ejecuta LoadVivOpexUseCase (registro de tipos del controlador) y traduce su AppError a HTTP."""
import unittest
from unittest import mock

import support as s
from api import home_loan_params_controller as controller
from application.use_cases.get_viv_opex_params_use_case import GetVivOpexParamsUseCase  # noqa: F401
from application.use_cases.load_viv_opex_use_case import LoadVivOpexUseCase
from infrastructure.repositories.in_memory_viv_opex_repository import InMemoryVivOpexRepository
from utils.errors import AppError


class Spy(LoadVivOpexUseCase):
    calls = []

    def execute(self, file_bytes, user, case_name):
        Spy.calls.append((user, case_name, bool(file_bytes)))
        return super().execute(file_bytes, user, case_name)


class VivOpexEndpointTest(unittest.TestCase):
    def test_el_registro_de_tipos_apunta_a_load_viv_opex_use_case(self):
        self.assertIs(controller.LOAD_USE_CASES["opex_vivienda"], LoadVivOpexUseCase)
        self.assertIs(controller.GET_USE_CASES["opex_vivienda"], controller.GetVivOpexParamsUseCase)

    def test_load_params_opex_ejecuta_load_viv_opex_use_case(self):
        Spy.calls = []
        repo = InMemoryVivOpexRepository()
        with mock.patch.dict(controller.LOAD_USE_CASES, {"opex_vivienda": Spy}):
            status, body = controller.load_params({"opex_vivienda": repo}, {"paramType": "opex_vivienda"}, {"x-usuario": "ana.ficticia"}, s.xlsx([s.row(), s.row(plazo=120)]))
        self.assertEqual((status, body["ok"], body["registros_cargados"]), (200, True, 2))
        self.assertEqual(Spy.calls, [("ana.ficticia", "Opex Vivienda", True)])
        self.assertEqual(repo.count_all(), 2)

    def test_app_error_del_caso_de_uso_se_traduce_a_http(self):
        repo = InMemoryVivOpexRepository()
        for code, http in (("BAD_REQUEST", 400), ("CONFIG_ERROR", 500), ("DB_WRITE_ERROR", 500), ("VALIDATION_ERROR", 422)):
            class Boom:
                def __init__(self, repository):
                    pass

                def execute(self, file_bytes, user, case_name):
                    raise AppError(message="falla", code=code, details={"fila_excel": 3, "field": "opex_ea"})
            with mock.patch.dict(controller.LOAD_USE_CASES, {"opex_vivienda": Boom}):
                status, body = controller.load_params({"opex_vivienda": repo}, {"paramType": "opex_vivienda"}, {}, b"x")
            self.assertEqual(status, http, code)
        self.assertEqual((body["ok"], body["errores"][0]["fila"], body["errores"][0]["columna"]), (False, 3, "opex_ea"))

    def test_get_audit_de_opex_no_esta_soportado(self):   # la HU no exige auditar el cargue
        status, body = controller.get_audit({"opex_vivienda": InMemoryVivOpexRepository()}, {"paramType": "opex_vivienda"})
        self.assertEqual(status, 400)

    def test_tipo_no_soportado_es_400(self):
        self.assertEqual(controller.load_params({"opex_vivienda": InMemoryVivOpexRepository(), "opex": InMemoryVivOpexRepository()}, {"paramType": "opex"}, {}, b"x")[0], 400)


if __name__ == "__main__":
    unittest.main()
