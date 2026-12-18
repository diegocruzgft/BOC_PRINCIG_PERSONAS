"""Pruebas de los sustitutos de sandbox de la plantilla de cargue (utils y GenericBulkRepository)."""
import json
import unittest

import support as s
import viv_cargue_support as v
from infrastructure.repositories.generic_bulk_repository import GenericBulkRepository
from utils.convert_data import parse_percent
from utils.errors import AppError
from utils.excel_validator import ExcelValidator, read_excel_frame
from utils.text_normalizer import fix_excel_columns
from utils.validator import Validator
from xlsx_writer import build_xlsx


class SustitutosTest(unittest.TestCase):
    def test_parse_percent(self):
        self.assertEqual(parse_percent(2.35, "C", "x"), 2.35)
        self.assertEqual(parse_percent(" 2,35 % ", "C", "x"), 2.35)
        self.assertIsNone(parse_percent(None, "C", "x"))
        self.assertIsNone(parse_percent("  ", "C", "x"))
        with self.assertRaises(AppError):
            parse_percent("abc", "C", "x")

    def test_validator(self):
        Validator.validate_non_empty("a")
        for bad in (None, "", "  ", float("nan")):
            with self.assertRaises(ValueError):
                Validator.validate_non_empty(bad)

    def test_frame_indices_y_normalizacion(self):
        df = read_excel_frame(build_xlsx([["Segmento", " línea "], ["a", "b"], [None, None], ["c", None]]))
        df = ExcelValidator.normalize_rows(df, ["Segmento", "Línea"])
        self.assertEqual([i for i, _ in df.iterrows()], [0, 2])   # indice original: fila Excel = indice + 2
        df = ExcelValidator.normalize_columns(fix_excel_columns(df, ["Segmento", "Línea"]))
        self.assertEqual(df.columns, ["SEGMENTO", "LÍNEA"])
        self.assertEqual([r["LÍNEA"] for _, r in df.iterrows()], ["b", None])


class GenericBulkTest(unittest.TestCase):
    def test_lotes_y_truncate_solo_en_el_primero(self):
        db = v.FakeDb()
        total = GenericBulkRepository(db).bulk_execute_sp("P", [{"n": i} for i in range(5)], batch_size=2, parameter_name="items_json", extra_params={"truncate": 1})
        self.assertEqual(total, 5)
        self.assertEqual([len(json.loads(p["items_json"])) for _, p in db.sp_calls], [2, 2, 1])
        self.assertEqual([p["truncate"] for _, p in db.sp_calls], [1, 0, 0])

    def test_reduce_el_lote_por_tamano_de_payload(self):
        db = v.FakeDb()
        GenericBulkRepository(db).bulk_execute_sp("P", [{"t": "x" * 100}] * 8, batch_size=8, max_payload_bytes=500, min_batch_size=2)
        self.assertTrue(all(len(json.loads(p["items_json"])) <= 4 for _, p in db.sp_calls))
        self.assertEqual(sum(len(json.loads(p["items_json"])) for _, p in db.sp_calls), 8)


if __name__ == "__main__":
    unittest.main()


class ConfGridScriptsTest(unittest.TestCase):
    def test_scripts_de_tbl_conf_grid_traen_str_id_y_columnas_de_la_hu(self):
        import os
        import re
        for name, grid, cols in (("25_conf_grid_viv_rp_actual.sql", "viv_rp_actual", v.RP_COLUMNS), ("26_conf_grid_viv_opex.sql", "viv_opex", v.OPEX_COLUMNS)):
            with open(os.path.join(s.ROOT, "db", "sql", name), encoding="utf-8") as fh:
                sql = fh.read()
            self.assertIn("SELECT '%s' AS STR_ID" % grid, sql)
            self.assertIn("MERGE ADMMPP.TBL_CONF_GRID", sql)
            self.assertEqual(json.loads(re.search(r"N'(\[.*?\])' AS COLUMNS_EXCEL", sql).group(1)), cols)
