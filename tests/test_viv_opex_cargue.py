"""HU-VIV_018 Opex Vivienda, flujo de la plantilla_backend_cargue v1: entidad VivOpex, repositorio VivOpexRepository y caso de
uso LoadVivOpexUseCase. El SP SP_MERGE_VIV_TASAS_OPEX de esta copia (db/sql/05) tiene otra firma (@JSON, @USUARIO) y no se modifica;
aqui se prueba el contrato de la plantilla (items_json, truncate=1) con una base simulada."""
import datetime
import json
import unittest
from unittest import mock

import support as s
import viv_cargue_support as v
from application.use_cases.load_viv_opex_use_case import GRID_ID, LoadVivOpexUseCase
from domain.entities.parameters_home_loan.viv_opex import VivOpex
from infrastructure.repositories.viv_opex_repository import VivOpexRepository
from utils.errors import AppError
from xlsx_writer import build_xlsx


def args(**over):
    base = dict(segmento="SEG_FICTICIO_A", linea="LINEA_FICTICIA_1", rango_plazo_inferior=60, rango_monto_inferior=1000000, opex_ea=2.35, user="ana.ficticia")
    base.update(over)
    return base


def xl(rows, header=v.OPEX_COLUMNS):
    return build_xlsx([header] + rows)


def use_case(db=None):
    db = db or v.FakeDb({GRID_ID: json.dumps(v.OPEX_COLUMNS, ensure_ascii=False)})
    return LoadVivOpexUseCase(VivOpexRepository(db)), db


class EntityTest(unittest.TestCase):
    def test_to_dict_plazo_y_monto_en_claves_propias(self):
        with mock.patch("domain.entities.parameters_home_loan.viv_opex.get_current_date", return_value=datetime.datetime(2026, 12, 18, 9, 30, 5)):
            d = VivOpex(**args()).to_dict()
        self.assertEqual(d, {"Segmento": "SEG_FICTICIO_A", "Linea": "LINEA_FICTICIA_1", "RangoPlazoInferior": 60.0, "RangoMontoInferior": 1000000.0,
                             "OpexEa": 2.35, "UserName": "ana.ficticia", "ProcessedDate": "2026-12-18 09:30:05"})
        self.assertNotEqual(d["RangoPlazoInferior"], d["RangoMontoInferior"])

    def test_repr_y_recorte(self):
        e = VivOpex(**args(segmento=" SEG_FICTICIO_A "))
        self.assertEqual(e.segmento, "SEG_FICTICIO_A")
        self.assertTrue(repr(e).startswith("VivOpex(segmento='SEG_FICTICIO_A', linea="))

    def test_obligatorios_y_rangos_con_mensaje_propio(self):
        for field in ("segmento", "linea", "user"):
            with self.assertRaises(AppError) as cm:
                VivOpex(**args(**{field: " "}))
            self.assertEqual((cm.exception.message, cm.exception.details["field"]), (f"El campo '{field}' es obligatorio.", field))
        for field in ("rango_plazo_inferior", "rango_monto_inferior"):
            for bad in (-1, float("nan"), "x", None):
                with self.assertRaises(AppError) as cm:
                    VivOpex(**args(**{field: bad}))
                self.assertEqual(cm.exception.message, f"El campo '{field}' debe ser un número mayor o igual a cero.")
                self.assertEqual(cm.exception.details["field"], field)
        for bad in (-0.1, 100.1, float("nan"), "x", None):
            with self.assertRaises(AppError) as cm:
                VivOpex(**args(opex_ea=bad))
            self.assertEqual(cm.exception.message, "El campo 'opex_ea' debe estar entre 0% y 100%.")
        VivOpex(**args(rango_plazo_inferior=0, rango_monto_inferior=0, opex_ea=0))
        VivOpex(**args(opex_ea=100))


class RepositoryTest(unittest.TestCase):
    def test_bulk_upsert_parametros(self):
        repo = VivOpexRepository(v.FakeDb())
        with mock.patch.object(VivOpexRepository, "bulk_execute_sp", return_value=2) as call:
            self.assertEqual(repo.bulk_upsert([{"a": 1}]), 2)
        call.assert_called_once_with(procedure_name="ADMMPP_PR.SP_MERGE_VIV_TASAS_OPEX", items=[{"a": 1}], batch_size=500, parameter_name="items_json",
                                    max_payload_bytes=5_000_000, min_batch_size=50, extra_params={"truncate": 1})

    def test_bulk_upsert_llega_al_sp_con_items_json_y_truncate(self):
        db = v.FakeDb()
        VivOpexRepository(db).bulk_upsert([{"a": 1}])
        (name, params), = db.sp_calls
        self.assertEqual((name, json.loads(params["items_json"]), params["truncate"]), ("ADMMPP_PR.SP_MERGE_VIV_TASAS_OPEX", [{"a": 1}], 1))

    def test_get_columns_excel(self):
        repo = VivOpexRepository(v.FakeDb({"VIV_OPEX": json.dumps(["Segmento", " Línea ", "Segmento"], ensure_ascii=False), "X_JSON": "nope", "X_OBJ": "{}"}))
        self.assertEqual(repo.get_columns_excel(" viv_opex"), ["Segmento", "Línea"])
        with self.assertRaisesRegex(ValueError, "obligatorio"):
            repo.get_columns_excel(" ")
        for str_id, text in (("NO_EXISTE", "No existe configuración"), ("X_JSON", "JSON válido"), ("X_OBJ", "array JSON")):
            with self.assertRaisesRegex(ValueError, text):
                repo.get_columns_excel(str_id)


class UseCaseTest(unittest.TestCase):
    def test_columnas_de_la_grid_y_bulk_upsert_con_to_dict(self):
        repo = mock.Mock(spec=["get_columns_excel", "bulk_upsert"])
        repo.get_columns_excel.return_value = v.OPEX_COLUMNS
        repo.bulk_upsert.return_value = 2
        rows = [["SEG_FICTICIO_A", "LINEA_FICTICIA_1", 60, 0, 2.35], ["SEG_FICTICIO_B", "LINEA_FICTICIA_2", 120, 5000000, "3,5%"]]
        self.assertEqual(LoadVivOpexUseCase(repo).execute(xl(rows), "ana", "opex"), 2)
        repo.get_columns_excel.assert_called_once_with("viv_opex")
        sent = repo.bulk_upsert.call_args[0][0]
        self.assertEqual([(d["RangoPlazoInferior"], d["RangoMontoInferior"], d["OpexEa"]) for d in sent], [(60.0, 0.0, 2.35), (120.0, 5000000.0, 3.5)])
        self.assertEqual({k for k in sent[0]}, {"Segmento", "Linea", "RangoPlazoInferior", "RangoMontoInferior", "OpexEa", "UserName", "ProcessedDate"})

    def test_error_con_numero_de_fila(self):
        uc, _ = use_case()
        rows = [["SEG_FICTICIO_A", "LINEA_FICTICIA_1", 60, 0, 2.35], ["SEG_FICTICIO_A", "LINEA_FICTICIA_1", 72, 0, 120]]
        with self.assertRaises(AppError) as cm:
            uc.execute(xl(rows), "ana", "opex")
        self.assertEqual(cm.exception.message, "Error en la fila 3: El campo 'opex_ea' debe estar entre 0% y 100%.")
        self.assertEqual((cm.exception.code, cm.exception.details["fila_excel"], cm.exception.details["case_name"]), ("VALIDATION_ERROR", 3, "opex"))

    def test_entrada_requerida_y_config_error(self):
        uc, _ = use_case()
        with self.assertRaises(AppError) as cm:
            uc.execute(b"", "ana", "opex")
        self.assertEqual(cm.exception.code, "BAD_REQUEST")
        with self.assertRaises(AppError) as cm:
            LoadVivOpexUseCase(object()).execute(xl([["a", "b", 1, 1, 1]]), "ana", "opex")
        self.assertEqual(cm.exception.code, "CONFIG_ERROR")
        uc, _ = use_case(v.FakeDb({}))
        with self.assertRaises(AppError) as cm:
            uc.execute(xl([["a", "b", 1, 1, 1]]), "ana", "opex")
        self.assertEqual(cm.exception.code, "CONFIG_ERROR")

    def test_parse_error_estructura_y_db_write_error(self):
        uc, _ = use_case()
        with self.assertRaises(AppError) as cm:
            uc.execute(b"basura", "ana", "opex")
        self.assertEqual(cm.exception.code, "PARSE_ERROR")
        with self.assertRaisesRegex(AppError, "Faltan columnas"):
            uc.execute(xl([["a", "b", 1, 1]], header=v.OPEX_COLUMNS[:-1]), "ana", "opex")

        def boom(name, params):
            raise RuntimeError("caida")
        uc, _ = use_case(v.FakeDb({GRID_ID: json.dumps(v.OPEX_COLUMNS, ensure_ascii=False)}, responder=boom))
        with self.assertRaises(AppError) as cm:
            uc.execute(xl([["SEG_FICTICIO_A", "LINEA_FICTICIA_1", 60, 0, 2.35]]), "ana", "opex")
        self.assertEqual(cm.exception.code, "DB_WRITE_ERROR")

    def test_mensaje_del_sp_llega_tal_cual(self):
        uc, _ = use_case(v.FakeDb({GRID_ID: json.dumps(v.OPEX_COLUMNS, ensure_ascii=False)}, responder=lambda n, p: {"ok": False, "message": "El registro que intenta cargar ya existe para la llave Segmento=A"}))
        with self.assertRaises(AppError) as cm:
            uc.execute(xl([["SEG_FICTICIO_A", "LINEA_FICTICIA_1", 60, 0, 2.35]]), "ana", "opex")
        self.assertEqual(cm.exception.message, "El registro que intenta cargar ya existe para la llave Segmento=A")


if __name__ == "__main__":
    unittest.main()
