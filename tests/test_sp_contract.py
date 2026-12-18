"""Contrato de los SP_MERGE_VIV_* de la Ola 2 (VIV_014, 015, 016, 019, 021, 022) frente al SP real SP_MERGE_VIV_FACTOR_AJUSTE_FTP.
Sin SQL Server: se revisa el TEXTO del SQL generado (firma, SET NOCOUNT/XACT_ABORT, sin THROW, los 14 pasos en orden, salida de una fila,
mensajes) y que el doble en memoria usa los mismos mensajes y el mismo orden de pasos. NO prueba que el SQL corra: eso solo se puede
validar contra un SQL Server."""
import json
import os
import re
import unittest
from datetime import datetime
from decimal import Decimal

import support as s
from api.home_loan_params_controller import LOAD_USE_CASES
from dependencies import REPOSITORIES
from infrastructure.repositories import in_memory_sp_merge, sp_spec as sp
from param_suite import IN_MEMORY

SQL_DIR = os.path.join(s.ROOT, "db", "sql")
NEW = {"otros_ing_egr_vivienda": "24_viv_019.sql", "ro_vivienda": "25_viv_021.sql", "cumplimiento_ro_vivienda": "21_viv_022.sql"}
REAL = {"factor_ajuste_ftp_vivienda": "27_replica_real_sp_viv_014.sql", "cor_score_vivienda": "28_replica_real_sp_viv_015.sql",
        "cor_pi_vivienda": "29_replica_real_sp_viv_016.sql"}
SPECS = {r.PARAM_TYPE: r.SP_SPEC for r, _ in REPOSITORIES if r.SP_SPEC is not None}


def sql(name):
    with open(os.path.join(SQL_DIR, name), encoding="utf-8") as fh:
        return fh.read()


def sp_text(name):
    """Solo el CREATE OR ALTER PROCEDURE (sin la cabecera de comentarios)"""
    t = sql(name)
    return t[t.index("CREATE OR ALTER PROCEDURE"):]


class SpContractTest(unittest.TestCase):
    def test_cada_sp_cumple_el_patron_de_14_pasos(self):
        for pt, name in list(NEW.items()) + list(REAL.items()):
            text = sp_text(name)
            self.assertIn("@items_json NVARCHAR(MAX)", text, pt)
            self.assertIn("@truncate   BIT = 0", text, pt)
            self.assertIn("SET NOCOUNT ON;", text, pt)
            self.assertIn("SET XACT_ABORT ON;", text, pt)
            self.assertNotIn("THROW", text, pt)  # las validaciones hacen SELECT + RETURN, no lanzan
            self.assertNotIn("por alinear", sql(name), pt)
            marks = [text.find("-- %s." % n) for n in ("1", "2", "3", "4", "5", "6")]
            self.assertTrue(all(m >= 0 for m in marks) and marks == sorted(marks), (pt, marks))
            for n in ("10", "11", "12 a 14", "13", "14"):
                self.assertIn("-- %s." % n, text, (pt, n))
            self.assertLess(text.index("-- 10."), text.index("-- 11."))
            self.assertLess(text.index("-- 11."), text.index("-- 12 a 14."))
            # salida: una sola fila con las 5 columnas; error con contadores NULL
            self.assertIn("AS ok", text)
            self.assertIn("@insertados AS insertados, 0 AS actualizados, @insertados AS afectados", text)
            # TRUNCATE solo despues de las validaciones y solo con @truncate = 1; duplicados contra la tabla solo con @truncate = 0
            self.assertIn("IF @truncate = 1 TRUNCATE TABLE", text, pt)
            self.assertLess(text.index("-- 11."), text.index("TRUNCATE TABLE"), pt)
            self.assertIn("IF ISNULL(@truncate, 0) = 0", text, pt)
            self.assertIn("WHERE NOT EXISTS (SELECT 1 FROM", text.split("-- 13.")[1], pt)
            self.assertIn("IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;", text, pt)
            self.assertIn("ERROR_MESSAGE()", text, pt)
            self.assertIn("UPPER(LTRIM(RTRIM(", text, pt)
            self.assertIn("INTO #src_mapped", text, pt)
            self.assertIn("STRING_AGG(", text, pt)

    def test_mensajes_del_doble_estan_en_el_sql(self):
        """Cada mensaje del doble en memoria (los de cada paso) aparece en el SQL de su SP."""
        for pt, name in list(NEW.items()) + list(REAL.items()):
            spec, text = SPECS[pt], sql(name)
            msgs = [sp.MSG_JSON, sp.MSG_EMPTY, sp.required_message(spec), sp.MSG_PLAZOS if spec.has_plazo_check else None]
            msgs += [r.message for r in sp.range_rules(spec)]
            msgs += [sp.NOT_FOUND[f.catalog] for f in spec.fields if f.kind == "catalog"]
            msgs += [sp.NOT_FOUND["productos"]] if spec.uses_product else []
            msgs += {"s0v2": [sp.MSG_DUP], "producto": [sp.MSG_DUP_PRODUCTO], "pi": [sp.MSG_PI_FILE, sp.MSG_PI_TABLE]}[spec.dup_style]
            for m in msgs:
                if m:
                    self.assertIn(m.replace("'", "''"), text, (pt, m))
            for f in spec.fields:  # propiedad JSON PascalCase y etiqueta de la llave en el mensaje S0 v2
                self.assertIn("j.%s" % f.json, text, (pt, f.json))
                if spec.dup_style == "s0v2" and f.key:
                    self.assertIn("N'%s='" % f.klabel, text, (pt, f.klabel))

    def test_mensaje_de_duplicado_por_hu(self):
        """Mensaje aplicado por HU: S0 v2 en los SP nuevos; el de su SP real en VIV_014, 015 y 016."""
        self.assertEqual({pt: SPECS[pt].dup_style for pt in SPECS},
                         {"otros_ing_egr_vivienda": "s0v2", "ro_vivienda": "s0v2", "cumplimiento_ro_vivienda": "s0v2",
                          "factor_ajuste_ftp_vivienda": "producto", "cor_score_vivienda": "s0v2", "cor_pi_vivienda": "pi"})
        self.assertEqual(sp.MSG_DUP, "El registro que intenta cargar ya existe para la llave ")
        self.assertEqual(sp.MSG_DUP_PRODUCTO, "El registro que intenta cargar ya existe para el producto ")
        self.assertEqual(sp.MSG_PI_FILE, "El archivo contiene registros duplicados por Segmento, Línea, Rango monto, Rango PI, Subrogación y Estado garantía.")
        self.assertEqual(sp.MSG_PI_TABLE, "Uno o más registros ya existen para la llave funcional definida.")
        # S0 v2 de los SP nuevos: se arma con CONCAT, sobre el primer duplicado, mismo mensaje en el archivo y contra la tabla
        for name in NEW.values():
            text = sp_text(name)
            self.assertEqual(text.count("CONCAT(N'El registro que intenta cargar ya existe para la llave '"), 2, name)
            self.assertIn("SELECT TOP (1) @msg = CONCAT(", text)
            self.assertIn("HAVING COUNT(*) > 1", text)
        # VIV_015 (real): etiquetas del SP real
        self.assertEqual([f.klabel for f in SPECS["cor_score_vivienda"].keys],
                         ["Segmento", "Línea", "Plazo", "Monto", "Score", "Subrogación", "Estado"])

    def test_spec_del_sp_coincide_con_las_columnas_del_caso_de_uso(self):
        """El contrato del SP (SP_SPEC) y las reglas de la HU del caso de uso (COLUMNS) describen los mismos campos, tipos, llave y rangos."""
        for pt, spec in SPECS.items():
            cols = LOAD_USE_CASES[pt].COLUMNS
            self.assertEqual([f.attr for f in spec.fields], [c.attr for c in cols], pt)
            for f, c in zip(spec.fields, cols):
                self.assertEqual((f.kind, f.key, f.catalog), (c.kind, c.key, c.catalog), (pt, f.attr))
                if f.kind in ("int", "pct"):
                    self.assertEqual((f.lo, f.hi), (c.lo, c.hi), (pt, f.attr))
                self.assertEqual(f.round4, c.round4, (pt, f.attr))
                self.assertEqual(bool(f.plazo_con), bool(c.plazo_con), (pt, f.attr))
                self.assertEqual(f.plazo_fijo, c.plazo_de_producto, (pt, f.attr))
            self.assertEqual(spec.sp, next(r for r, _ in REPOSITORIES if r.PARAM_TYPE == pt).SP_MERGE)

    def test_orden_de_los_pasos_en_el_doble(self):
        """Cada paso solo se evalua si pasaron los anteriores (mismo orden que el SQL)."""
        spec = SPECS["otros_ing_egr_vivienda"]
        good = dict(Segmento="SEG_FICTICIO_A", Linea="LINEA_FICTICIA_1", RangoPlazoInferior=60, RangoMontoInferior=0, OtrosIngresosEgresosEa="1%",
                    Producto="VIVIENDA", UserName="u", ProcessedDate="2026-12-18T10:00:00")
        cats = dict(segmentos=["SEG_FICTICIO_A"], lineas=["LINEA_FICTICIA_1"], productos=["VIVIENDA"])
        run = lambda items, truncate=True, table=(): in_memory_sp_merge.run(  # noqa: E731
            spec, items if isinstance(items, str) else json.dumps(items), truncate, catalogs=cats, plazos={"VIVIENDA": [60, 120]},
            table=list(table), now=datetime(2026, 12, 18))
        msg = lambda r: r[0].message  # noqa: E731
        self.assertEqual(msg(run("no es json")), sp.MSG_JSON)                                        # 1
        self.assertEqual(msg(run([])), sp.MSG_EMPTY)                                                 # 3
        self.assertEqual(msg(run([dict(good, RangoMontoInferior="x", Segmento="NO")])), sp.required_message(spec))   # 4 antes que 7
        self.assertEqual(msg(run([dict(good, RangoMontoInferior=-1, Segmento="NO")])), "El campo Rango monto inferior debe ser mayor o igual a 0.")  # 5 antes que 7
        self.assertEqual(msg(run([dict(good, Segmento="NO", RangoPlazoInferior=61)])), sp.NOT_FOUND["segmentos"] + "NO")  # 7 antes que 9
        self.assertEqual(msg(run([dict(good, RangoPlazoInferior=61)])), sp.plazos_message([("VIVIENDA", 61)]))        # 9 antes que 10
        dup = msg(run([good, dict(good)]))
        self.assertEqual(dup, "El registro que intenta cargar ya existe para la llave Segmento=SEG_FICTICIO_A, Línea=LINEA_FICTICIA_1, "
                              "Rango plazo inferior=60, Rango monto inferior=0")                      # 10
        ok, new = run([good])
        self.assertTrue(ok.ok)
        self.assertEqual((ok.message, ok.insertados, ok.actualizados, ok.afectados), (None, 1, 0, 1))  # 14: exito
        self.assertEqual(new[0]["otros_ingresos_egresos_ea"], Decimal("0.01"))
        # 11: contra la tabla solo con truncate = 0, mismo mensaje S0 v2; con truncate = 1 reemplaza
        self.assertEqual(msg(run([good], truncate=False, table=new)), dup)
        r = run([good], truncate=True, table=new)
        self.assertTrue(r[0].ok)
        self.assertEqual(len(r[1]), 1)
        # truncate = 0 sin duplicados: agrega a lo que habia (NOT EXISTS)
        r = run([dict(good, RangoMontoInferior=5)], truncate=False, table=new)
        self.assertEqual((r[0].insertados, len(r[1])), (1, 2))

    def test_contadores_nulos_en_error_y_mensaje_nulo_en_exito(self):
        spec = SPECS["cumplimiento_ro_vivienda"]
        err, new = in_memory_sp_merge.run(spec, "[]", True, catalogs={}, plazos={}, table=[], now=datetime(2026, 12, 18))
        self.assertEqual((err.ok, err.insertados, err.actualizados, err.afectados, new), (False, None, None, None, None))

    def test_objetos_reales_no_se_crean_como_nuevos(self):
        """VIV_014, 015 y 016 YA EXISTEN: ningun SQL propone tablas, vistas, SP ni auditoria con otros nombres para ellos; solo replicas con
        los nombres reales, rotuladas como tales."""
        files = [f for f in os.listdir(SQL_DIR) if f.endswith(".sql")]
        allsql = "\n".join(sql(f) for f in files)
        for gone in ("TBL_VIV_COR_PI", "TBL_VIV_COR_SCORE", "VW_VIV_COR_PI", "VW_VIV_COR_SCORE", "SP_MERGE_VIV_COR_PI", "SP_MERGE_VIV_COR_SCORE",
                     "TBL_VIV_AUDITORIA_COR_", "SP_MERGE_VIV_RECHAZ_COR_", "TBL_VIV_AUD_FACTOR_AJUSTE_FTP", "SP_RCHZ_VIV_FACTOR_AJUSTE_FTP",
                     "TBL_VIV_TIPOS_TASA", "TBL_VIV_ESTADOS_GARANTIA ", "STR_NOMBRE_TIPO"):
            self.assertNotIn(gone, allsql, gone)
        for f in ("20_replica_real_tablas_vistas.sql", "27_replica_real_sp_viv_014.sql", "28_replica_real_sp_viv_015.sql", "29_replica_real_sp_viv_016.sql"):
            self.assertRegex(sql(f), r"R[ÉE]PLICA DEL (DDL|CONTRATO)")
        t = sql("20_replica_real_tablas_vistas.sql")
        for real in ("TBL_VIV_FACTOR_AJUSTE_FTP", "VW_VIV_FACTOR_AJUSTE_FTP", "TBL_VIV_COSTO_RIESGO", "VW_VIV_COSTO_RIESGO", "TBL_VIV_COSTO_RIESGO_PI",
                     "VW_VIV_COSTO_RIESGO_PI", "NUM_ID_FACTOR_AJUSTE_FTP", "NUM_FACTOR_AJUSTE_FTP", "NUM_ID_COSTO_RIESGO", "NUM_ID_PRODUCTOS_TIPO_CREDITO",
                     "NUM_COSTO_RIESGO_EA", "NUM_COSTO_RIESGO_PI_EA", "NUM_RANGO_PI_INFERIOR", "DECIMAL(18,2)", "DECIMAL(9,6)"):
            self.assertIn(real, t, real)
        c = sql("10_tablas_apoyo_ola2.sql")
        for real in ("ADMMPP.TBL_PRODUCTOS", "STR_DESCRIPCION", "ADMMPP.TBL_TIPO_TASA_GEN", "STR_DSCRP_TIPO", "ADMMPP.TBL_PRODUCTO_PLAZOS",
                     "ADMMPP.TBL_VIV_ESTADOS_GARANTIAS"):
            self.assertIn(real, c, real)

    def test_el_doble_de_cada_parametro_nuevo_sigue_el_contrato(self):
        for pt in SPECS:
            repo = IN_MEMORY[pt]()
            self.assertIs(type(repo).SP_SPEC, SPECS[pt])
            self.assertIsNone(type(repo).SP_REJECT)  # no hay SP de rechazo: la auditoria la escribe el repositorio


class CellValueTest(unittest.TestCase):
    """El caso de uso solo da FORMATO a las celdas (no valida): lo demas es del SP."""
    cv = staticmethod(LOAD_USE_CASES["otros_ing_egr_vivienda"].cell_value)

    def col(self, pt, attr):
        return next(c for c in LOAD_USE_CASES[pt].COLUMNS if c.attr == attr)

    def test_porcentaje_viaja_como_porcentaje_para_que_el_sp_divida_entre_100(self):
        c = self.col("otros_ing_egr_vivienda", "otros_ingresos_egresos_ea")
        self.assertEqual([self.cv(c, v) for v in (0.125, 0.0141, "0.0141", "12.5%", "0,5", -1, 0)], ["12.5%", "1.41%", "1.41%", "12.5%", "50%", "-100%", "0%"])
        self.assertEqual(self.cv(c, "abc"), "abc")  # no se valida: el SP lo rechaza
        self.assertIsNone(self.cv(c, "  "))

    def test_enteros_y_booleanos(self):
        i = self.col("otros_ing_egr_vivienda", "rango_plazo_inferior")
        self.assertEqual([self.cv(i, v) for v in (60, 60.0, 12.5, "abc")], [60, 60, "12.5", "abc"])
        b = self.col("cor_score_vivienda", "subrogacion")
        self.assertEqual([self.cv(b, v) for v in (True, False, "Sí", " no ")], [True, False, "Sí", "no"])


if __name__ == "__main__":
    unittest.main()
