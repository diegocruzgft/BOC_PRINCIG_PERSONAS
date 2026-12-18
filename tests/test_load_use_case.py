import unittest
from datetime import datetime

import support as s
from application.use_cases.load_opex_home_loan_params_use_case import iso
from infrastructure.repositories import in_memory_sp_merge_viv_tasas_opex as sp
from infrastructure.repositories.in_memory_opex_home_loan_repository import InMemoryOpexHomeLoanRepository


class LoadUseCaseTest(unittest.TestCase):
    def setUp(self):
        self.repo = InMemoryOpexHomeLoanRepository()

    def test_carga_valida_reemplaza_y_registra_ultimo_cargue(self):
        r = s.load(self.repo, s.xlsx([s.row(), s.row(plazo=120)]), user="ana.ficticia")
        self.assertTrue(r.ok, r.errors)
        self.assertEqual((r.loaded, r.replaced), (2, 0))
        last = self.repo.get_last_load()
        self.assertEqual(last.usuario, "ana.ficticia")
        self.assertRegex(iso(last.fecha_hora), r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")
        self.assertEqual(r.fecha_hora, iso(last.fecha_hora))

    def test_segundo_cargue_exitoso_reemplaza_todo(self):
        s.load(self.repo, s.xlsx([s.row(), s.row(plazo=120)]))
        r = s.load(self.repo, s.xlsx([s.row(seg="SEG_FICTICIO_B", plazo=180)]), user="beto.ficticio")
        self.assertTrue(r.ok)
        self.assertEqual(r.replaced, 2)
        rows = s.snapshot(self.repo)
        self.assertEqual([x.segmento for x in rows], ["SEG_FICTICIO_B"])
        self.assertEqual(self.repo.get_last_load().usuario, "beto.ficticio")

    def test_duplicado_en_archivo_mensaje_s0_v2(self):
        r = s.load(self.repo, s.xlsx([s.row(), s.row(plazo=120), s.row(opex=7.0)]))
        self.assertFalse(r.ok)
        self.assertEqual(s.codes(r), ["LLAVE_DUPLICADA"])
        self.assertEqual(r.errors[0]["mensaje"], "El registro que intenta cargar ya existe para la llave Segmento=SEG_FICTICIO_A, "
                         "Línea=LINEA_FICTICIA_1, Rango plazo inferior=60, Rango monto inferior=0")

    def test_duplicado_contra_la_tabla_mismo_mensaje(self):
        # @truncate = 0 (el cargue de la HU usa 1, pero el SP lo soporta): mismo mensaje que en el archivo
        import json
        s.load(self.repo, s.xlsx([s.row()]))
        item = {"Producto": "VIVIENDA", "Segmento": "seg_ficticio_a", "Linea": "LINEA_FICTICIA_1", "RangoPlazoInferior": "60",
                "RangoMontoInferior": "0", "OpexEa": "5"}
        res = self.repo.merge(json.dumps([item]), False, "u", "f.xlsx", datetime(2026, 1, 1))
        self.assertFalse(res.ok)
        self.assertEqual(res.message, "El registro que intenta cargar ya existe para la llave Segmento=SEG_FICTICIO_A, "
                         "Línea=LINEA_FICTICIA_1, Rango plazo inferior=60, Rango monto inferior=0")
        self.assertEqual((res.insertados, res.actualizados, res.afectados), (None, None, None))

    def test_duplicado_ignora_mayusculas_del_catalogo(self):
        r = s.load(self.repo, s.xlsx([s.row(), s.row(seg="seg_ficticio_a")]))
        self.assertEqual(s.codes(r), ["LLAVE_DUPLICADA"])
        self.assertIn("Segmento=SEG_FICTICIO_A,", r.errors[0]["mensaje"])  # descripcion canonica del catalogo

    def test_columna_faltante(self):
        r = s.load(self.repo, s.xlsx([s.row()[:4]], header=s.COLS[:4]))
        self.assertFalse(r.ok)
        self.assertEqual(s.codes(r), ["COLUMNA_FALTANTE"])
        self.assertIn("OPEX_EA", r.errors[0]["mensaje"])

    def test_columna_adicional_se_ignora(self):
        r = s.load(self.repo, s.xlsx([s.row() + ["x"]], header=s.COLS + ["Comentario"]))
        self.assertTrue(r.ok, r.errors)
        self.assertFalse(hasattr(s.snapshot(self.repo)[0], "comentario"))

    def test_columna_duplicada_se_rechaza(self):
        r = s.load(self.repo, s.xlsx([s.row() + [1]], header=s.COLS + ["OPEX_EA"]))
        self.assertEqual(s.codes(r), ["COLUMNA_DUPLICADA"])

    def test_validaciones_del_sp_mensajes(self):
        req = sp.MSG_REQUIRED
        cases = [(s.row(opex="abc"), req), (s.row(plazo=12.5), req), (s.row(plazo=0), req), (s.row(monto="x"), req),
                 (s.row(opex=101), sp.MSG_OPEX_RANGE), (s.row(opex=-1), sp.MSG_OPEX_RANGE), (s.row(monto=-5), sp.MSG_MONTO),
                 (s.row(opex=12.123456), sp.MSG_OPEX_DECIMALS)]
        for row, msg in cases:
            r = s.load(self.repo, s.xlsx([row]))
            self.assertEqual((s.codes(r), r.errors[0]["mensaje"]), (["VALIDACION_SP"], msg), row)
            self.assertIsNone(r.errors[0]["fila"])  # el SP devuelve un mensaje, no la fila

    def test_limites_validos_y_formatos_de_opex(self):
        # el SP quita %, cambia coma por punto y divide entre 100; se muestra de nuevo como porcentaje
        rows = [s.row(opex=0), s.row(plazo=120, opex=100), s.row(plazo=180, opex="12.5%"), s.row(plazo=240, opex="12,5")]
        r = s.load(self.repo, s.xlsx(rows))
        self.assertTrue(r.ok, r.errors)
        from decimal import Decimal
        self.assertEqual(sorted(x.opex_ea for x in s.snapshot(self.repo)), [Decimal(0), Decimal("12.5"), Decimal("12.5"), Decimal(100)])

    def test_el_orden_de_los_pasos_del_sp(self):
        # tipo invalido (paso 4) gana a rango (paso 5) y a catalogo (paso 6)
        r = s.load(self.repo, s.xlsx([s.row(opex=500), s.row(seg="NO_EXISTE", plazo=120, opex="abc")]))
        self.assertEqual(r.errors[0]["mensaje"], sp.MSG_REQUIRED)
        # rango (paso 5) gana a catalogo (paso 6)
        r = s.load(self.repo, s.xlsx([s.row(seg="NO_EXISTE", opex=500)]))
        self.assertEqual(r.errors[0]["mensaje"], sp.MSG_OPEX_RANGE)

    def test_campo_obligatorio_vacio(self):
        r = s.load(self.repo, s.xlsx([[None, "LINEA_FICTICIA_1", 60, 0, 5.0]]))
        self.assertEqual((s.codes(r), r.errors[0]["mensaje"]), (["VALIDACION_SP"], sp.MSG_REQUIRED))

    def test_catalogos_se_validan_en_el_sp_con_listas(self):
        r = s.load(self.repo, s.xlsx([s.row(seg="NO_EXISTE", lin="OTRA", plazo=61)]))
        self.assertEqual(r.errors[0]["mensaje"], sp.MSG_NO_SEGMENTOS + "NO_EXISTE")
        r = s.load(self.repo, s.xlsx([s.row(lin="X1"), s.row(lin="X2", plazo=120), s.row(lin="X1", plazo=180)]))
        self.assertEqual(r.errors[0]["mensaje"], sp.MSG_NO_LINEAS + "X1, X2")
        r = s.load(self.repo, s.xlsx([s.row(plazo=61), s.row(plazo=62)]))
        self.assertEqual(r.errors[0]["mensaje"], sp.MSG_PLAZOS + "VIVIENDA - plazo 61, VIVIENDA - plazo 62")
        # el catalogo viene del repositorio (TBL_*), no de listas fijas: con otro catalogo, el mismo archivo es valido
        repo2 = InMemoryOpexHomeLoanRepository(segmentos=["NO_EXISTE"], lineas=["NO_EXISTE"], plazos={"VIVIENDA": [61]})
        self.assertTrue(s.load(repo2, s.xlsx([s.row(seg="no_existe", lin="NO_EXISTE", plazo=61)])).ok)
        # producto no parametrizado (el backend lo envia desde PRODUCTO_VIVIENDA)
        repo3 = InMemoryOpexHomeLoanRepository(plazos={"OTRO": [60]})
        self.assertEqual(s.load(repo3, s.xlsx([s.row()])).errors[0]["mensaje"], sp.MSG_NO_PRODUCTOS + "VIVIENDA")

    def test_plazos_concatenados_con_punto_y_coma(self):
        self.assertEqual(self.repo.productos["VIVIENDA"], "60;120;180;240")

    def test_contrato_de_salida_del_sp(self):
        import json
        item = {"Producto": "VIVIENDA", "Segmento": "SEG_FICTICIO_A", "Linea": "LINEA_FICTICIA_1", "RangoPlazoInferior": "60",
                "RangoMontoInferior": "0", "OpexEa": "5"}
        now = datetime(2026, 1, 1)
        ok = self.repo.merge(json.dumps([item]), True, "u", "f.xlsx", now)
        self.assertEqual((ok.ok, ok.message, ok.insertados, ok.actualizados, ok.afectados), (True, None, 1, 0, 1))
        bad = self.repo.merge("no es json", True, "u", "f.xlsx", now)
        self.assertEqual((bad.ok, bad.message, bad.insertados), (False, sp.MSG_JSON, None))
        self.assertEqual(self.repo.merge("[]", True, "u", "f.xlsx", now).message, sp.MSG_EMPTY)
        self.assertEqual(len(s.snapshot(self.repo)), 1)  # los rechazos no tocaron la tabla (TRUNCATE solo tras validar)

    def test_cargue_fallido_deja_datos_previos_intactos(self):
        s.load(self.repo, s.xlsx([s.row(), s.row(plazo=120)]))
        before, last = s.snapshot(self.repo), self.repo.get_last_load()
        for bad in (s.xlsx([s.row(), s.row()]), s.xlsx([s.row(opex=500)]), b"no es un excel"):
            self.assertFalse(s.load(self.repo, bad, user="otro").ok)
        self.assertEqual(s.snapshot(self.repo), before)
        self.assertEqual(self.repo.get_last_load(), last)
        last = self.repo.get_audit(1, 10)[0][0]
        self.assertEqual(last.resultado, "RECHAZADO")

    def test_falla_de_infraestructura_no_cambia_nada(self):
        s.load(self.repo, s.xlsx([s.row()]))
        before = s.snapshot(self.repo)
        self.repo.fail_on_replace = True
        r = s.load(self.repo, s.xlsx([s.row(plazo=120)]))
        self.assertEqual(s.codes(r), ["ERROR_REPOSITORIO"])
        self.assertEqual(s.snapshot(self.repo), before)

    def test_archivo_vacio_o_sin_registros(self):
        self.assertEqual(s.codes(s.load(self.repo, s.xlsx([]))), ["ESTRUCTURA_INVALIDA"])
        self.assertEqual(s.codes(s.load(self.repo, b"")), ["ESTRUCTURA_INVALIDA"])

    def test_filas_vacias_intermedias_se_omiten(self):
        data = s.build_xlsx([s.COLS, s.row(), [], [], s.row(opex=500)])
        r = s.load(self.repo, data)   # las filas vacias se omiten; el SP valida las demas
        self.assertEqual((s.codes(r), r.errors[0]["mensaje"]), (["VALIDACION_SP"], sp.MSG_OPEX_RANGE))


if __name__ == "__main__":
    unittest.main()
