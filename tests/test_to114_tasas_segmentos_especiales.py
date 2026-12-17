"""HU TO_114 Tasas segmentos especiales. Supuestos S114-1..3 (ver docs/ola4)."""
import base64
import json
import os
import threading
import unittest
import urllib.error
import urllib.request
from unittest import mock

import support_ola4 as s
from mpp_ola4.adapters.in_memory import InMemoryOla4Repository
from mpp_ola4.query_use_cases import GetSpecialSegmentsUseCase
import local_runner_ola4

PT = "special_segments"


class LoadTest(unittest.TestCase):
    def setUp(self):
        self.repo = InMemoryOla4Repository()

    def load(self, rows, **kw):
        return s.load(self.repo, PT, s.xlsx(rows, s.SSE_COLS), **kw)

    def test_carga_valida_y_ultimo_cargue(self):
        r = self.load([s.sse_row(), s.sse_row(d="DESTINO_FICTICIO_2")], user="ana.ficticia")
        self.assertTrue(r.ok, r.errors)
        self.assertEqual((r.loaded, r.replaced), (2, 0))
        self.assertEqual(self.repo.get_last_load(PT)["usuario"], "ana.ficticia")

    def test_criterio2_cada_cargue_borra_todo_lo_anterior(self):
        self.load([s.sse_row(), s.sse_row(d="DESTINO_FICTICIO_2"), s.sse_row(d="DESTINO_FICTICIO_3")])
        r = self.load([s.sse_row(sg="SEG_FICTICIO_B")], user="beto.ficticio")
        self.assertTrue(r.ok)
        self.assertEqual(r.replaced, 3)
        self.assertEqual([x["segmento"] for x in s.snapshot(self.repo, PT)], ["SEG_FICTICIO_B"])
        self.assertEqual(self.repo.get_last_load(PT)["usuario"], "beto.ficticio")

    def test_cargue_fallido_no_borra_nada(self):
        self.load([s.sse_row(), s.sse_row(d="DESTINO_FICTICIO_2")])
        before = s.snapshot(self.repo, PT)
        r = self.load([s.sse_row(sg="NO_EXISTE")])
        self.assertFalse(r.ok)
        self.assertEqual(s.snapshot(self.repo, PT), before)

    def test_caida_a_mitad_del_cargue_no_deja_cambios(self):
        self.load([s.sse_row()])
        before = s.snapshot(self.repo, PT)
        self.repo.fail_on_replace = True
        r = self.load([s.sse_row(sg="SEG_FICTICIO_C")])
        self.assertEqual(s.codes(r), ["ERROR_REPOSITORIO"])
        self.assertEqual(s.snapshot(self.repo, PT), before)

    def test_catalogos_s114_3(self):
        r = self.load([s.sse_row(se="NO_EXISTE", sg="SEG_X", d="DEST_X")])
        self.assertEqual(s.codes(r), ["FUERA_DE_CATALOGO"] * 3)
        self.assertEqual([e["columna"] for e in r.errors], ["SEGMENTO ESPECIAL", "SEGMENTO", "DESTINO"])
        self.assertEqual(r.errors[0]["fila"], 2)

    def test_catalogo_sin_distinguir_mayusculas_y_guarda_escritura_del_catalogo(self):
        r = self.load([s.sse_row(sg="seg_ficticio_a")])
        self.assertTrue(r.ok, r.errors)
        self.assertEqual(s.snapshot(self.repo, PT)[0]["segmento"], "SEG_FICTICIO_A")

    def test_bandera_apagada_no_valida_catalogos(self):
        with mock.patch.dict(os.environ, {"OLA4_S114_VALIDATE_CATALOGS": "0"}):
            r = self.load([s.sse_row(se="CUALQUIERA", sg="SEG_X", d="DEST_X")])
        self.assertTrue(r.ok, r.errors)

    def test_catalogo_se_lee_del_repositorio(self):
        self.repo.catalogs["destinations_catalog"].append("DESTINO_NUEVO")
        self.assertTrue(self.load([s.sse_row(d="DESTINO_NUEVO")]).ok)

    def test_campo_obligatorio_y_bandera(self):
        r = self.load([s.sse_row(estado=None)])
        self.assertEqual((s.codes(r), r.errors[0]["columna"]), (["VALOR_AUSENTE"], "ESTADO"))
        with mock.patch.dict(os.environ, {"OLA4_S114_REQUIRE_ALL_FIELDS": "0"}):
            self.assertTrue(self.load([s.sse_row(estado=None)]).ok)

    def test_tasa_invalida(self):
        r = self.load([s.sse_row(tasa="abc"), s.sse_row(tasa=-1, d="DESTINO_FICTICIO_2")])
        self.assertEqual(s.codes(r), ["VALOR_INVALIDO"] * 2)
        self.assertEqual([e["fila"] for e in r.errors], [2, 3])

    def test_columna_faltante_y_adicional(self):
        r = s.load(self.repo, PT, s.xlsx([s.sse_row()[:7]], s.SSE_COLS[:7]))
        self.assertEqual(s.codes(r), ["COLUMNA_FALTANTE"])
        r = s.load(self.repo, PT, s.xlsx([s.sse_row() + ["x"]], s.SSE_COLS + ["EXTRA"]))
        self.assertTrue(r.ok, r.errors)

    def test_archivo_no_xlsx(self):
        self.assertEqual(s.codes(s.load(self.repo, PT, b"no es un excel")), ["ESTRUCTURA_INVALIDA"])


class GridTest(unittest.TestCase):
    def setUp(self):
        self.repo = InMemoryOla4Repository()
        r = s.load(self.repo, PT, s.fixture("tasas_segmentos_especiales_valido.xlsx"))
        self.assertTrue(r.ok, r.errors)

    def get(self, **q):
        return GetSpecialSegmentsUseCase(self.repo).execute(q)

    def test_10_por_pagina(self):
        self.assertEqual([len(self.get(page=p)["items"]) for p in (1, 2, 3)], [10, 10, 4])
        self.assertEqual(self.get()["total_pages"], 3)
        self.assertEqual(self.get()["nombre"], "Tasas segmentos especiales")

    def test_orden_ascendente_por_los_5_campos(self):
        rows = self.repo.query(PT, {}, 1, 100)[0]
        keys = [tuple(r[f].casefold() for f in ("segmento_especial", "segmento", "destino", "seguro_cuota_protegida", "seguro_vive_la_vida")) for r in rows]
        self.assertEqual(keys, sorted(keys))
        self.assertEqual(rows[0]["segmento_especial"], "SEG_ESPECIAL_FICTICIO_1")
        self.assertEqual((rows[0]["seguro_cuota_protegida"], rows[1]["seguro_cuota_protegida"]), ("NO", "SI"))

    def test_filtro_contiene_sin_distinguir_mayusculas_en_cada_campo(self):
        self.assertEqual(self.get(segmento_especial="ficticio_2")["total"], 12)
        self.assertEqual(self.get(segmento="seg_ficticio_b")["total"], 8)
        self.assertEqual(self.get(destino="_2")["total"], 12)
        self.assertEqual(self.get(seguro_cuota_protegida="si")["total"], 12)
        self.assertEqual(self.get(seguro_vive_la_vida="no")["total"], 12)
        self.assertEqual(self.get(segmento="seg_ficticio_b", destino="1", seguro_cuota_protegida="si")["total"], 2)

    def test_filtro_sin_resultados_y_pagina_invalida(self):
        self.assertEqual(self.get(segmento="zzz")["items"], [])
        from mpp_ola4.query_use_cases import InvalidRequest
        with self.assertRaises(InvalidRequest):
            self.get(page="0")

    def test_tasa_se_entrega_como_texto_decimal(self):
        self.assertIsInstance(self.get()["items"][0]["tasa_especial_mv"], str)


class FixturesTest(unittest.TestCase):
    def run_file(self, name):
        return s.load(InMemoryOla4Repository(), PT, s.fixture(name))

    def test_valido(self):
        self.assertEqual(self.run_file("tasas_segmentos_especiales_valido.xlsx").loaded, 24)

    def test_fuera_de_catalogo(self):
        r = self.run_file("tasas_segmentos_especiales_fuera_de_catalogo.xlsx")
        self.assertEqual([(e["fila"], e["columna"]) for e in r.errors], [(3, "SEGMENTO ESPECIAL"), (4, "SEGMENTO"), (5, "DESTINO")])

    def test_columna_faltante(self):
        self.assertEqual(s.codes(self.run_file("tasas_segmentos_especiales_columna_faltante.xlsx")), ["COLUMNA_FALTANTE"])


class HttpTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = local_runner_ola4.serve(InMemoryOla4Repository(), port=0)
        cls.base = "http://127.0.0.1:%d" % cls.srv.server_address[1]
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.srv.server_close()

    def call(self, method, path, body=None, headers=None):
        req = urllib.request.Request(self.base + path, data=body, method=method, headers=headers or {})
        try:
            with urllib.request.urlopen(req) as resp:
                return resp.status, json.loads(resp.read())
        except urllib.error.HTTPError as exc:
            return exc.code, json.loads(exc.read())

    def upload(self, name):
        payload = json.dumps({"fileName": name, "contentBase64": base64.b64encode(s.fixture(name)).decode()}).encode()
        return self.call("POST", "/api/load-params?paramType=special_segments", payload,
                         {"Content-Type": "application/json", "X-Usuario": "ana.http"})

    def test_flujo(self):
        st, out = self.upload("tasas_segmentos_especiales_fuera_de_catalogo.xlsx")
        self.assertEqual(st, 422)
        self.assertEqual(self.call("GET", "/api/get-params?paramType=special_segments")[1]["total"], 0)
        st, out = self.upload("tasas_segmentos_especiales_valido.xlsx")
        self.assertEqual((st, out["registros_cargados"]), (200, 24))
        st, out = self.upload("tasas_segmentos_especiales_segundo_cargue.xlsx")
        self.assertEqual((st, out["registros_cargados"], out["registros_reemplazados"]), (200, 3, 24))
        st, grid = self.call("GET", "/api/get-params?paramType=special_segments&segmento=seg_ficticio")
        self.assertEqual((st, grid["total"], grid["ultimo_cargue"]["usuario"]), (200, 3, "ana.http"))

    def test_tipo_no_soportado_y_sin_edicion_ni_borrado(self):
        self.assertEqual(self.call("GET", "/api/get-params?paramType=nada")[0], 400)
        for method in ("PUT", "DELETE", "PATCH"):
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                urllib.request.urlopen(urllib.request.Request(self.base + "/api/get-params?paramType=special_segments", method=method))
            self.assertIn(ctx.exception.code, (404, 501))


if __name__ == "__main__":
    unittest.main()
