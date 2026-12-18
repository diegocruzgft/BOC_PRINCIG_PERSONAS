"""Guarda de texto de la Ola 4: cada doble de SP y su SQL no deben divergir. No ejecuta SQL (no hay SQL Server): solo comprueba que
cada mensaje del doble esta en el archivo SQL y que el SQL sigue el contrato y el orden de pasos del SP de referencia
(SP_MERGE_VIV_FACTOR_AJUSTE_FTP). TO_117 no tiene SP: es una consulta de lectura (get-audit)."""
import os
import unittest

import support_ola4 as s
from application.use_cases.load_commercial_plant_use_case import SP_DUPLICATE_MESSAGE
from infrastructure.repositories import in_memory_sp_merge_planta_comercial as sp116
from infrastructure.repositories import in_memory_sp_merge_tasas_seg_especiales as sp114


def sql(name):
    with open(os.path.join(s.ROOT, "db", "sql_ola4", name), encoding="utf-8") as fh:
        return fh.read()


SQL114, SQL116 = sql("11_tasas_segmentos_especiales.sql"), sql("12_planta_comercial.sql")
COMMON = ["ISJSON", "OPENJSON", "No se encontraron registros", "Verifique los campos obligatorios", "BEGIN TRANSACTION",
          "TRUNCATE TABLE", "INSERT INTO ADMMPP.TBL_", "ROLLBACK"]


class SpContractTextTest(unittest.TestCase):
    def check_common(self, text, module, extra_marks):
        self.assertGreaterEqual(len([k for k in vars(module) if k.startswith("MSG_")]), 4)
        for k, v in vars(module).items():
            if k.startswith("MSG_"):
                self.assertIn(v.rstrip(), text, k)
        self.assertRegex(text, r"@items_json\s+NVARCHAR\(MAX\)")
        self.assertRegex(text, r"@truncate\s+BIT\s*=\s*0")
        self.assertIn("SET NOCOUNT ON", text)
        self.assertIn("SET XACT_ABORT ON", text)
        self.assertNotIn("THROW", text)
        for col in ("ok", "message", "insertados", "actualizados", "afectados"):
            self.assertRegex(text, r"AS %s\b" % col)
        self.assertNotIn("por alinear", text.lower())
        marks = COMMON[:4] + extra_marks + COMMON[4:]
        pos = [text.index(m) for m in marks]
        self.assertEqual(pos, sorted(pos), "los pasos no estan en el orden del SP de referencia")

    def test_to114(self):
        self.check_common(SQL114, sp114, ["debe ser mayor o igual a 0", "INTO #src_mapped", "STRING_AGG"])
        self.assertIn("ADMMPP.TBL_SEGMENTOS_ESPECIALES", SQL114)
        self.assertIn("NO APLICA", SQL114)   # pasos 9, 10 y 11 documentados como no aplicables
        self.assertNotIn("ya existe para la llave", SQL114)   # TO_114: sin llave unica definida (Q-114-1)

    def test_to116_mensaje_real_del_sp_existente(self):
        self.check_common(SQL116, sp116, ["INTO #src_mapped", "HAVING COUNT(*) > 1"])
        self.assertEqual(SP_DUPLICATE_MESSAGE, "El archivo contiene códigos comerciales duplicados.")
        self.assertIn(SP_DUPLICATE_MESSAGE, SQL116)
        self.assertNotIn("ya existe para la llave", SQL116)   # no es S0 v2: el SP ya existe

    def test_to117_sin_sp(self):
        self.assertNotIn("CREATE OR ALTER PROCEDURE", sql("13_historico_valor_unico.sql"))


if __name__ == "__main__":
    unittest.main()
