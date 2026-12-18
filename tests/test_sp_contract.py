"""Guarda de texto: el doble del SP y el SQL real del SP no deben divergir. No ejecuta SQL (no hay SQL Server): solo
comprueba que cada mensaje del doble esta en db/sql/05_sp_merge_viv_tasas_opex.sql y que el SQL sigue el patron."""
import os
import re
import unittest

import support as s
from infrastructure.repositories import in_memory_sp_merge_viv_tasas_opex as sp

SQL = open(os.path.join(s.ROOT, "db", "sql", "05_sp_merge_viv_tasas_opex.sql"), encoding="utf-8").read()


class SpContractTextTest(unittest.TestCase):
    def test_cada_mensaje_del_doble_esta_en_el_sql(self):
        msgs = [v for k, v in vars(sp).items() if k.startswith("MSG_")]
        self.assertGreaterEqual(len(msgs), 10)
        for m in msgs:
            self.assertIn(m.rstrip(), SQL, m)

    def test_firma_y_salida(self):
        self.assertRegex(SQL, r"@items_json\s+NVARCHAR\(MAX\)")
        self.assertRegex(SQL, r"@truncate\s+BIT\s*=\s*0")
        self.assertIn("SET NOCOUNT ON", SQL)
        self.assertIn("SET XACT_ABORT ON", SQL)
        self.assertNotIn("THROW", SQL)
        for col in ("ok", "message", "insertados", "actualizados", "afectados"):
            self.assertRegex(SQL, r"AS %s\b" % col)

    def test_catorce_pasos_en_orden(self):
        marks = ["ISJSON", "OPENJSON", "No se encontraron registros", "Verifique los campos", "debe ser mayor o igual a 0",
                 "INTO #src_mapped", "STRING_AGG", "STRING_SPLIT", "HAVING COUNT(*) > 1", "@truncate, 0) = 0",
                 "BEGIN TRANSACTION", "TRUNCATE TABLE", "WHERE NOT EXISTS (SELECT 1 FROM ADMMPP.TBL_VIV_TASAS_OPEX", "ROLLBACK"]
        pos = [SQL.index(m) for m in marks]
        self.assertEqual(pos, sorted(pos))

    def test_sin_marca_por_alinear_ni_sp_de_rechazo(self):
        self.assertNotIn("por alinear", SQL.lower())
        self.assertFalse(os.path.exists(os.path.join(s.ROOT, "db", "sql", "06_sp_merge_viv_rechaz_tasas_opex.sql")))

    def test_catalogos_reales(self):
        for obj in ("ADMMPP.TBL_PRODUCTOS", "ADMMPP.TBL_PRODUCTO_PLAZOS", "STR_DESCRIPCION", "NUM_ID_PRODUCTOS_TIPO_CREDITO"):
            self.assertIn(obj, SQL)
        self.assertNotIn("TBL_VIV_PRODUCTO_PLAZOS", SQL)


if __name__ == "__main__":
    unittest.main()
