"""HU TO_116 Planta comercial. Supuestos S116-1..3 (ver docs/ola4)."""
import json
import unittest

import support_ola4 as s
from utils.errors import AppError
from application.use_cases.load_commercial_plant_use_case import SP_DUPLICATE_MESSAGE
from infrastructure.repositories import in_memory_sp_merge_planta_comercial as sp

PT = "commercial_plant"
MSG = "El archivo contiene códigos comerciales duplicados."   # mensaje REAL de SP_INSERT_PLANTA_COMERCIAL (no es S0 v2)


class LoadTest(unittest.TestCase):
    def setUp(self):
        self.repo = s.make_repos()

    def load(self, rows, **kw):
        return s.load(self.repo, PT, s.xlsx(rows, s.PC_COLS), **kw)

    def test_carga_valida(self):
        r = self.load([s.pc_row(), s.pc_row("COM002")])
        self.assertTrue(r.ok, r.errors)
        self.assertEqual(r.loaded, 2)

    def test_mensaje_real_del_sp_existente(self):
        self.assertEqual(SP_DUPLICATE_MESSAGE, sp.MSG_DUP)
        self.assertEqual(MSG, sp.MSG_DUP)

    def test_criterio1_duplicado_exacto_rechaza_todo_el_cargue(self):
        self.load([s.pc_row("OLD1")])
        before = s.snapshot(self.repo, PT)
        r = self.load([s.pc_row("COM001"), s.pc_row("COM002"), s.pc_row("COM001", "otro")])
        self.assertFalse(r.ok)
        self.assertEqual(len(r.errors), 1)  # un solo mensaje del SP, sin llave ni filas
        e = r.errors[0]
        self.assertEqual((e["codigo"], e["mensaje"], e["fila"]), ("LLAVE_DUPLICADA", MSG, None))
        self.assertNotIn("filas", e)
        self.assertEqual(s.snapshot(self.repo, PT), before)  # no se cargo ninguna fila, ni siquiera las validas
        self.assertEqual(self.repo["file_load_control"].get_loads(PT)[-1].resultado, "RECHAZADO")

    def test_duplicado_sin_distinguir_mayusculas_ni_espacios(self):
        for variante in ("com001", " COM001 ", "Com 001", "C O M0 01", "COM\u00a0001"):
            r = self.load([s.pc_row("COM001"), s.pc_row(variante)])
            self.assertEqual((s.codes(r), r.errors[0]["mensaje"]), (["LLAVE_DUPLICADA"], MSG), variante)

    def test_varios_duplicados_y_triple_un_solo_mensaje(self):
        r = self.load([s.pc_row("A1"), s.pc_row("B1"), s.pc_row("a1"), s.pc_row("b1"), s.pc_row("A 1")])
        self.assertEqual([(e["codigo"], e["mensaje"]) for e in r.errors], [("LLAVE_DUPLICADA", MSG)])

    def test_codigo_numerico_de_excel(self):
        self.assertEqual(s.codes(self.load([s.pc_row(1001), s.pc_row(1001.0)])), ["LLAVE_DUPLICADA"])
        self.assertTrue(self.load([s.pc_row(1001), s.pc_row(1002)]).ok)
        self.assertEqual(s.snapshot(self.repo, PT)[0]["codigo"], "1001")

    def test_codigo_vacio_y_campos_obligatorios_los_valida_la_entidad(self):
        for row, field, column in ((s.pc_row(None), "codigo", "CÓDIGO DEL COMERCIAL"), (s.pc_row(zona=None), "zona_comercial", "ZONA COMERCIAL"),
                                    (s.pc_row(usuario=None), "usuario_comercial_originador", "USUARIO COMERCIAL ORIGINADOR")):
            r = self.load([row])
            self.assertEqual((s.codes(r), r.errors[0]["mensaje"], r.errors[0]["columna"]),
                             (["VALIDATION_ERROR"], f"Error en la fila 2: El campo '{field}' es obligatorio.", column))

    def test_codigo_vacio_no_se_toma_como_duplicado(self):
        r = self.load([s.pc_row(None), s.pc_row(None, "x")])
        self.assertEqual([e["mensaje"] for e in r.errors], ["Error en la fila 2: El campo 'codigo' es obligatorio."])  # el primero corta
        self.assertNotIn("LLAVE_DUPLICADA", s.codes(r))

    def test_orden_de_los_pasos_del_sp(self):
        run = lambda items, truncate=True, table=(): sp.run(json.dumps(items) if not isinstance(items, str) else items, truncate,
                                                            table=list(table), now=None)
        good = {"Codigo": "A", "UsuarioComercialOriginador": "u", "ZonaComercial": "z"}
        self.assertEqual(run("no es json")[0].message, sp.MSG_JSON)
        self.assertEqual(run([])[0].message, sp.MSG_EMPTY)
        self.assertEqual(run([dict(good, ZonaComercial=None), dict(good, Codigo="a")])[0].message, sp.MSG_REQUIRED)
        self.assertEqual(run([good, dict(good, Codigo=" a ")])[0].message, sp.MSG_DUP)
        res, new = run([good])
        self.assertEqual((res.ok, res.message, res.insertados, res.actualizados, res.afectados), (True, None, 1, 0, 1))

    def test_truncate_cero_agrega_solo_codigos_nuevos(self):
        good = {"Codigo": "A", "UsuarioComercialOriginador": "u", "ZonaComercial": "z"}
        _, table = sp.run(json.dumps([good]), True, table=[], now=None)
        res, table = sp.run(json.dumps([dict(good, Codigo="a 1"), dict(good, Codigo=" A ")]), False, table=table, now=None)
        self.assertEqual((res.insertados, [t["codigo"] for t in table]), (1, ["A", "a 1"]))

    def test_reemplazo_total_y_columna_faltante(self):
        self.load([s.pc_row("A"), s.pc_row("B")])
        r = self.load([s.pc_row("C")])
        self.assertEqual((r.ok, r.replaced), (True, 2))
        r = s.load(self.repo, PT, s.xlsx([s.pc_row()[:2]], s.PC_COLS[:2]))
        self.assertEqual(s.codes(r), ["VALIDATION_ERROR"])

    def test_caida_de_repositorio_no_cambia_nada(self):
        self.load([s.pc_row("A")])
        self.repo[PT].fail_on_replace = True
        with self.assertRaises(AppError) as ctx:
            self.load([s.pc_row("B")])
        self.assertEqual(ctx.exception.code, "DB_WRITE_ERROR")
        self.assertEqual([x["codigo"] for x in s.snapshot(self.repo, PT)], ["A"])


class GridTest(unittest.TestCase):
    def setUp(self):
        self.repo = s.make_repos()
        r = s.load(self.repo, PT, s.fixture("planta_comercial_valida.xlsx"))
        self.assertTrue(r.ok, r.errors)

    def test_criterio2_orden_por_zona_ascendente_y_columnas_en_orden_actual(self):
        out = s.get_params(self.repo, PT)
        zonas = [i["zona_comercial"] for i in out["items"]]
        self.assertEqual(zonas, sorted(zonas, key=str.casefold))
        self.assertEqual(zonas[0], "ZONA_CENTRO")
        self.assertEqual(out["total"], 12)
        self.assertEqual(list(out["items"][0])[:3], ["codigo", "usuario_comercial_originador", "zona_comercial"])  # orden de columnas intacto

    def test_orden_estable_dentro_de_una_zona_y_sin_distinguir_mayusculas(self):
        repo = s.make_repos()
        s.load(repo, PT, s.xlsx([s.pc_row("B", zona="zona_b"), s.pc_row("A", zona="ZONA_A"), s.pc_row("C", zona="Zona_B"), s.pc_row("D", zona="ZONA_A")], s.PC_COLS))
        self.assertEqual([r["codigo"] for r in s.snapshot(repo, PT)], ["A", "D", "B", "C"])

    def test_paginacion_de_10(self):
        self.assertEqual([len(s.get_params(self.repo, PT, page=p)["items"]) for p in (1, 2)], [10, 2])


class FixturesTest(unittest.TestCase):
    def run_file(self, name):
        return s.load(s.make_repos(), PT, s.fixture(name))

    def test_valida(self):
        self.assertEqual(self.run_file("planta_comercial_valida.xlsx").loaded, 12)

    def test_duplicados(self):
        r = self.run_file("planta_comercial_duplicados.xlsx")
        self.assertEqual(s.codes(r), ["LLAVE_DUPLICADA"])
        self.assertEqual(r.errors[0]["mensaje"], MSG)

    def test_columna_faltante(self):
        self.assertEqual(s.codes(self.run_file("planta_comercial_columna_faltante.xlsx")), ["VALIDATION_ERROR"])


if __name__ == "__main__":
    unittest.main()
