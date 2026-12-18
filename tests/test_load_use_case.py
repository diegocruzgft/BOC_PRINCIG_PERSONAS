import unittest

import support as s
from application.use_cases.load_opex_home_loan_params_use_case import iso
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

    def test_duplicado_en_archivo_mensaje_exacto(self):
        r = s.load(self.repo, s.xlsx([s.row(), s.row(plazo=120), s.row(opex=7.0)]))
        self.assertFalse(r.ok)
        dup = [e for e in r.errors if e["codigo"] == "LLAVE_DUPLICADA"]
        self.assertEqual(len(dup), 1)
        self.assertEqual(dup[0]["mensaje"], "El registro que intenta cargar ya existe para la llave SEG_FICTICIO_A - LINEA_FICTICIA_1 - 60 - 0")
        self.assertEqual(dup[0]["fila"], 4)

    def test_duplicado_ignora_mayusculas_del_catalogo(self):
        r = s.load(self.repo, s.xlsx([s.row(), s.row(seg="seg_ficticio_a")]))
        self.assertEqual(s.codes(r), ["LLAVE_DUPLICADA"])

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

    def test_fuera_de_rango(self):
        for opex in (101, -1, "abc", 12.123456):
            r = s.load(self.repo, s.xlsx([s.row(opex=opex)]))
            self.assertEqual(s.codes(r), ["VALOR_INVALIDO"], opex)
        r = s.load(self.repo, s.xlsx([s.row(monto=-5)]))
        self.assertEqual(s.codes(r), ["VALOR_INVALIDO"])
        r = s.load(self.repo, s.xlsx([s.row(plazo=12.5)]))
        self.assertEqual(s.codes(r), ["VALOR_INVALIDO"])

    def test_limites_validos_y_formatos_de_opex(self):
        rows = [s.row(opex=0), s.row(plazo=120, opex=100), s.row(plazo=180, opex="12.5%"), s.row(plazo=240, opex="12.5")]
        r = s.load(self.repo, s.xlsx(rows))
        self.assertTrue(r.ok, r.errors)
        from decimal import Decimal
        self.assertEqual(sorted(x.opex_ea for x in s.snapshot(self.repo)), [Decimal(0), Decimal("12.5"), Decimal("12.5"), Decimal(100)])

    def test_campo_obligatorio_vacio(self):
        r = s.load(self.repo, s.xlsx([[None, "LINEA_FICTICIA_1", 60, 0, 5.0]]))
        self.assertEqual(s.codes(r), ["VALOR_AUSENTE"])

    def test_catalogos_se_validan_contra_el_repositorio(self):
        r = s.load(self.repo, s.xlsx([s.row(seg="NO_EXISTE", lin="NO_EXISTE", plazo=61)]))
        self.assertEqual(sorted(s.codes(r)), ["FUERA_DE_CATALOGO"] * 3)
        # el catalogo viene del repositorio, no de listas fijas: con otro catalogo, el mismo archivo es valido
        repo2 = InMemoryOpexHomeLoanRepository(segmentos=["NO_EXISTE"], lineas=["NO_EXISTE"], plazos={"VIVIENDA": [61]})
        self.assertTrue(s.load(repo2, s.xlsx([s.row(seg="NO_EXISTE", lin="NO_EXISTE", plazo=61)])).ok)

    def test_cargue_fallido_deja_datos_previos_intactos(self):
        s.load(self.repo, s.xlsx([s.row(), s.row(plazo=120)]))
        before, last = s.snapshot(self.repo), self.repo.get_last_load()
        for bad in (s.xlsx([s.row(), s.row()]), s.xlsx([s.row(opex=500)]), b"no es un excel"):
            self.assertFalse(s.load(self.repo, bad, user="otro").ok)
        self.assertEqual(s.snapshot(self.repo), before)
        self.assertEqual(self.repo.get_last_load(), last)
        self.assertEqual(self.repo.get_audit(1, 10)[0][0].resultado, "RECHAZADO")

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

    def test_filas_vacias_intermedias_conservan_numero_de_fila(self):
        data = s.build_xlsx([s.COLS, s.row(), [], [], s.row(opex=500)])
        r = s.load(self.repo, data)
        self.assertEqual(r.errors[0]["fila"], 5)


if __name__ == "__main__":
    unittest.main()
