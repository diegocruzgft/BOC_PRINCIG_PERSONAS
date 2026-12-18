"""HU VIV_018: pruebas por pieza de la plantilla de cargue (entidad VivOpex, repositorio VivOpexRepository, caso de uso LoadVivOpexUseCase)."""
import json
import math
import unittest

import support as s
from application.use_cases.load_viv_opex_use_case import GRID_ID, LoadVivOpexUseCase
from domain.entities.parameters_home_loan.viv_opex import VivOpex
from infrastructure.repositories.in_memory_viv_opex_repository import InMemoryVivOpexRepository
from infrastructure.repositories.viv_opex_repository import VivOpexRepository
from utils.errors import AppError


def entity(**changes):
    args = {"segmento": " SEG_FICTICIO_A ", "linea": "LINEA_FICTICIA_1", "rango_plazo_inferior": 60, "rango_monto_inferior": 1500000, "opex_ea": 2.35, "user": " ana.ficticia "}
    args.update(changes)
    return VivOpex(**args)


class VivOpexEntityTest(unittest.TestCase):
    def assert_field_error(self, field, **changes):
        with self.assertRaises(AppError) as ctx:
            entity(**changes)
        self.assertEqual(ctx.exception.code, "VALIDATION_ERROR")
        self.assertEqual(ctx.exception.details["field"], field)
        self.assertIn(field, ctx.exception.message)
        return ctx.exception

    def test_to_dict_cada_clave_con_su_valor_plazo_y_monto_separados(self):
        d = entity().to_dict()
        self.assertEqual(set(d), {"Segmento", "Linea", "RangoPlazoInferior", "RangoMontoInferior", "OpexEa", "UserName", "ProcessedDate"})
        self.assertEqual((d["Segmento"], d["Linea"], d["UserName"]), ("SEG_FICTICIO_A", "LINEA_FICTICIA_1", "ana.ficticia"))
        self.assertEqual(d["RangoPlazoInferior"], 60.0)        # el plazo NO lleva el monto
        self.assertEqual(d["RangoMontoInferior"], 1500000.0)
        self.assertEqual(d["OpexEa"], 2.35)                    # porcentaje visible: el SP divide entre 100
        self.assertRegex(d["ProcessedDate"], r"^\d{4}-\d\d-\d\d \d\d:\d\d:\d\d$")

    def test_obligatorios(self):
        for field in ("segmento", "linea", "user"):
            for empty in (None, "", "   "):
                self.assert_field_error(field, **{field: empty})

    def test_mensaje_propio_por_campo(self):
        messages = set()
        for field, bad in (("segmento", ""), ("linea", ""), ("user", ""), ("rango_plazo_inferior", -1), ("rango_monto_inferior", -1), ("opex_ea", 100.01)):
            messages.add(self.assert_field_error(field, **{field: bad}).message)
        self.assertEqual(len(messages), 6)

    def test_rangos_numericos(self):
        for field in ("rango_plazo_inferior", "rango_monto_inferior"):
            for bad in (-0.1, "abc", None, math.nan):
                self.assert_field_error(field, **{field: bad})
            self.assertEqual(getattr(entity(**{field: 0}), field), 0.0)
        for bad in (-0.01, 100.01, "abc", None, math.nan):
            self.assert_field_error("opex_ea", opex_ea=bad)
        self.assertEqual((entity(opex_ea=0).opex_ea, entity(opex_ea=100).opex_ea), (0.0, 100.0))

    def test_repr_con_todos_los_campos(self):
        text = repr(entity())
        self.assertTrue(text.startswith("VivOpex("))
        for part in ("segmento='SEG_FICTICIO_A'", "linea='LINEA_FICTICIA_1'", "rango_plazo_inferior=60.0", "rango_monto_inferior=1500000.0",
                     "opex_ea=2.35", "user='ana.ficticia'", "processed_date='"):
            self.assertIn(part, text)


class RecordingDb:
    def __init__(self, grid_rows=None, sp_row=(True, None, 1, 0, 1)):
        self.grid_rows, self.sp_row, self.fetches, self.sp_calls = grid_rows, sp_row, [], []

    def fetch_all(self, sql, params=None):
        self.fetches.append((sql, params))
        return self.grid_rows

    def execute_sp(self, procedure_name, params):
        self.sp_calls.append((procedure_name, params))
        return self.sp_row


class VivOpexRepositoryTest(unittest.TestCase):
    def test_bulk_upsert_parametros_enviados_al_sp(self):
        db = RecordingDb()
        repo = VivOpexRepository(db)
        calls = []
        repo.bulk_execute_sp = lambda **kw: calls.append(kw) or 7
        self.assertEqual(repo.bulk_upsert([{"a": 1}]), 7)
        self.assertEqual(calls, [{"procedure_name": "ADMMPP_PR.SP_MERGE_VIV_TASAS_OPEX", "items": [{"a": 1}], "batch_size": 500, "parameter_name": "items_json",
                                  "max_payload_bytes": 5_000_000, "min_batch_size": 50, "extra_params": {"truncate": 1}}])

    def test_bulk_upsert_llega_al_sp_con_items_json_y_truncate(self):
        db = RecordingDb()
        self.assertEqual(VivOpexRepository(db).bulk_upsert([{"Segmento": "A"}])["afectados"], 1)   # ola2: dict de totales
        self.assertEqual(db.sp_calls, [("ADMMPP_PR.SP_MERGE_VIV_TASAS_OPEX", {"items_json": json.dumps([{"Segmento": "A"}]), "truncate": 1})])

    def test_lotes_truncate_solo_en_el_primero_y_suma_afectados(self):
        db = RecordingDb(sp_row=(True, None, 2, 0, 2))
        items = [{"n": i} for i in range(5)]
        self.assertEqual(VivOpexRepository(db).bulk_upsert(items, batch_size=2)["afectados"], 6)   # ola2: dict de totales
        self.assertEqual([c[1]["truncate"] for c in db.sp_calls], [1, 0, 0])

    def test_rechazo_del_sp_lanza_app_error_con_su_mensaje(self):
        db = RecordingDb(sp_row=(False, "mensaje del SP", None, None, None))
        with self.assertRaises(AppError) as ctx:
            VivOpexRepository(db).bulk_upsert([{"a": 1}])
        self.assertEqual((ctx.exception.message, ctx.exception.details["source"]), ("mensaje del SP", "stored_procedure"))

    def test_get_columns_excel(self):
        db = RecordingDb(grid_rows=[('["Segmento", " Línea ", "Segmento", "", 5]',)])
        columns = VivOpexRepository(db).get_columns_excel("  viv_opex ")
        self.assertEqual(columns, ["Segmento", "Línea"])
        sql, params = db.fetches[0]
        self.assertIn("ADMMPP.TBL_CONF_GRID", sql)
        self.assertEqual(params, {"str_id": "VIV_OPEX"})

    def test_get_columns_excel_errores(self):
        repo = lambda rows: VivOpexRepository(RecordingDb(grid_rows=rows))
        for bad in (None, "", "  ", 5):
            with self.assertRaises(ValueError):
                repo([]).get_columns_excel(bad)
        for rows in ([], [(None,)], [("no json",)], [('{"a": 1}',)], [('[" ", 3]',)]):
            with self.assertRaises(ValueError, msg=rows):
                repo(rows).get_columns_excel("viv_opex")


class LoadVivOpexUseCaseTest(unittest.TestCase):
    def setUp(self):
        self.repo = InMemoryVivOpexRepository()
        self.use_case = LoadVivOpexUseCase(self.repo)

    def run_case(self, data, user="ana.ficticia", case="opex"):
        return self.use_case.execute(data, user, case)

    def test_columnas_vienen_de_tbl_conf_grid_con_el_grid_id_de_la_hu(self):
        self.assertEqual(GRID_ID, "viv_opex")
        asked = []
        original = self.repo.get_columns_excel
        self.repo.get_columns_excel = lambda str_id: asked.append(str_id) or original(str_id)
        self.assertEqual(self.run_case(s.xlsx([s.row()]))["afectados"], 1)   # ola2: GenericBulkRepository devuelve el dict de totales
        self.assertEqual(asked, ["viv_opex"])
        # con otra configuracion en TBL_CONF_GRID el mismo archivo cambia de resultado
        self.repo.grid["viv_opex"] = ["Segmento", "Línea", "Rango_plazo_inferior", "Rango_monto_inferior", "Otra"]
        with self.assertRaises(AppError) as ctx:
            self.run_case(s.xlsx([s.row()]))
        self.assertEqual(ctx.exception.code, "VALIDATION_ERROR")   # ola2: ExcelValidator genérico (la referencia: COLUMNA_FALTANTE)

    def test_bulk_upsert_recibe_la_lista_de_to_dict(self):
        received = []
        self.repo.bulk_upsert = lambda items: received.append(items) or 2
        self.assertEqual(self.run_case(s.xlsx([s.row(), s.row(plazo=120, monto=500, opex="2,35%")])), 2)
        items = received[0]
        self.assertEqual([i["RangoPlazoInferior"] for i in items], [60.0, 120.0])
        self.assertEqual([i["RangoMontoInferior"] for i in items], [0.0, 500.0])
        self.assertEqual([i["OpexEa"] for i in items], [5.0, 2.35])
        self.assertEqual(set(items[0]), {"Segmento", "Linea", "RangoPlazoInferior", "RangoMontoInferior", "OpexEa", "UserName", "ProcessedDate"})
        self.assertEqual(items[0]["UserName"], "ana.ficticia")

    def test_error_con_numero_de_fila(self):
        with self.assertRaises(AppError) as ctx:
            self.run_case(s.xlsx([s.row(), s.row(plazo=120), s.row(plazo=180, opex=150)]), case="opex")
        e = ctx.exception
        self.assertEqual(e.message, "Error en la fila 4: El campo 'opex_ea' debe estar entre 0% y 100%.")
        self.assertEqual((e.code, e.details["fila_excel"], e.details["case_name"], e.details["field"]), ("VALIDATION_ERROR", 4, "opex", "opex_ea"))

    def test_entrada_requerida(self):
        for args in ((b"", "u", "c"), (b"x", "", "c"), (b"x", "u", "")):
            with self.assertRaises(AppError) as ctx:
                self.use_case.execute(*args)
            self.assertEqual(ctx.exception.code, "BAD_REQUEST")

    def test_config_error_sin_bulk_upsert(self):
        class Sin:
            def get_columns_excel(self, str_id):
                return []
        with self.assertRaises(AppError) as ctx:
            LoadVivOpexUseCase(Sin()).execute(b"x", "u", "c")
        self.assertEqual(ctx.exception.code, "CONFIG_ERROR")

    def test_config_error_si_falla_la_configuracion_de_columnas(self):
        del self.repo.grid["viv_opex"]
        with self.assertRaises(AppError) as ctx:
            self.run_case(s.xlsx([s.row()]))
        self.assertEqual(ctx.exception.code, "CONFIG_ERROR")

    def test_parse_error_y_db_write_error(self):
        with self.assertRaises(AppError) as ctx:
            self.run_case(b"no es un excel")
        self.assertEqual(ctx.exception.code, "PARSE_ERROR")
        self.repo.fail_on_replace = True
        with self.assertRaises(AppError) as ctx:
            self.run_case(s.xlsx([s.row()]))
        self.assertEqual(ctx.exception.code, "DB_WRITE_ERROR")

    def test_rechazo_del_sp_se_propaga_con_su_mensaje(self):
        with self.assertRaises(AppError) as ctx:
            self.run_case(s.xlsx([s.row(seg="NO_EXISTE")]))
        self.assertEqual(ctx.exception.details["source"], "stored_procedure")
        self.assertIn("NO_EXISTE", ctx.exception.message)


if __name__ == "__main__":
    unittest.main()
