"""Guarda de texto (HU-VIV_020): el doble del SP y el SQL real del SP no deben divergir. No ejecuta SQL (no hay SQL Server):
solo comprueba que cada mensaje del doble esta en db/sql/24_sp_merge_viv_tasas_rntb_pnd_ct.sql y que el SQL sigue el patron."""
import os
import unittest

import support as s
from infrastructure.repositories import in_memory_sp_merge_viv_tasas_rntb_pnd_ct as sp

with open(os.path.join(s.ROOT, "db", "sql", "24_sp_merge_viv_tasas_rntb_pnd_ct.sql"), encoding="utf-8") as _fh:
    SQL = _fh.read()
TBL = "ADMMPP.TBL_VIV_TASAS_RENTAB_POND_ACT"


class SpContractTextTest(unittest.TestCase):
    def test_cada_mensaje_del_doble_esta_en_el_sql(self):
        msgs = [v for k, v in vars(sp).items() if k.startswith("MSG_")]
        self.assertEqual(len(msgs), 13)
        for m in msgs:
            self.assertIn(m.rstrip(), SQL, m)

    def test_mensaje_duplicado_s0_v2_en_los_dos_pasos(self):
        self.assertEqual(SQL.count("El registro que intenta cargar ya existe para la llave Segmento="), 2)   # paso 10 y paso 11
        for campo in ("Segmento=", "Línea=", "Rango inferior RP actual=", "Clúster=", "Rango clúster="):
            self.assertEqual(SQL.count(campo), 2, campo)

    def test_firma_y_salida(self):
        self.assertRegex(SQL, r"@items_json\s+NVARCHAR\(MAX\)")
        self.assertRegex(SQL, r"@truncate\s+BIT\s*=\s*0")
        self.assertIn("SET NOCOUNT ON", SQL)
        self.assertIn("SET XACT_ABORT ON", SQL)
        self.assertNotIn("THROW", SQL)
        for col in ("ok", "message", "insertados", "actualizados", "afectados"):
            self.assertRegex(SQL, r"AS %s\b" % col)

    def test_propiedades_json_pascal_case(self):
        for prop in ("Segmento", "Linea", "RangoInferiorRpActual", "Cluster", "RangoCluster", "PisoRpActual", "TechoRpActual",
                     "PondPortafolioActual", "PondPortafolioNuevo", "UserName", "ProcessedDate"):
            self.assertIn("'$.%s'" % prop, SQL)

    def test_catorce_pasos_en_orden(self):
        marks = ["ISJSON", "OPENJSON", "No se encontraron registros", "Verifique los campos", "debe estar entre -9999999999%",
                 "INTO #src_mapped", "STRING_AGG", "-- 9. Plazo por producto: NO aplica", "HAVING COUNT(*) > 1", "@truncate, 0) = 0",
                 "BEGIN TRANSACTION", "TRUNCATE TABLE", "WHERE NOT EXISTS (SELECT 1 FROM " + TBL, "ROLLBACK"]
        pos = [SQL.index(m) for m in marks]
        self.assertEqual(pos, sorted(pos))

    def test_truncate_solo_con_bandera_y_despues_de_validar(self):
        self.assertIn("IF @truncate = 1 TRUNCATE TABLE " + TBL, SQL)
        self.assertGreater(SQL.index("TRUNCATE TABLE"), SQL.index("HAVING COUNT(*) > 1"))

    def test_sin_marca_por_alinear_ni_sp_de_rechazo(self):
        self.assertNotIn("por alinear", SQL.lower())
        self.assertFalse(os.path.exists(os.path.join(s.ROOT, "db", "sql", "25_sp_merge_viv_rechaz_trpa.sql")))
        for name in os.listdir(os.path.join(s.ROOT, "db", "sql")):
            if name[:2] in ("20", "21", "22", "23", "24"):
                with open(os.path.join(s.ROOT, "db", "sql", name), encoding="utf-8") as fh:
                    self.assertNotIn("por alinear", fh.read().lower(), name)

    def test_tabla_por_ids_con_nombres_reales(self):
        with open(os.path.join(s.ROOT, "db", "sql", "21_tbl_viv_tasas_rentab_pond_act.sql"), encoding="utf-8") as fh:
            tabla = fh.read()
        for col in ("NUM_ID_PRODUCTOS_TIPO_CREDITO", "STR_USUARIO_CREACION", "DTM_FECHA_CREACION"):
            self.assertIn(col, tabla)
        self.assertIn("NUM_ID_PRODUCTOS_TIPO_CREDITO", SQL)
        self.assertIn("DECIMAL(9,6)", tabla)


if __name__ == "__main__":
    unittest.main()
