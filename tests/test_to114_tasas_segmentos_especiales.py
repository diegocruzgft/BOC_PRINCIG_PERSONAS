"""HU TO_114 Tasas segmentos especiales. Supuestos S114-1..3 (ver docs/ola4)."""
import base64
import json
import threading
import unittest
import urllib.error
import urllib.request

import support_ola4 as s
from utils.errors import AppError
from domain.exceptions import InvalidRequest
from infrastructure.repositories import in_memory_sp_merge_tasas_seg_especiales as sp
import local_runner_ola4

PT = "special_segments"


class LoadTest(unittest.TestCase):
    def setUp(self):
        self.repo = s.make_repos()

    def load(self, rows, **kw):
        return s.load(self.repo, PT, s.xlsx(rows, s.SSE_COLS), **kw)

    def test_carga_valida_y_ultimo_cargue(self):
        r = self.load([s.sse_row(), s.sse_row(d="DESTINO_FICTICIO_2")], user="ana.ficticia")
        self.assertTrue(r.ok, r.errors)
        self.assertEqual((r.loaded, r.replaced), (2, 0))
        self.assertEqual(self.repo["file_load_control"].get_last_load(PT).usuario, "ana.ficticia")

    def test_criterio2_cada_cargue_borra_todo_lo_anterior(self):
        self.load([s.sse_row(), s.sse_row(d="DESTINO_FICTICIO_2"), s.sse_row(d="DESTINO_FICTICIO_3")])
        r = self.load([s.sse_row(sg="SEG_FICTICIO_B")], user="beto.ficticio")
        self.assertTrue(r.ok)
        self.assertEqual(r.replaced, 3)
        self.assertEqual([x["segmento"] for x in s.snapshot(self.repo, PT)], ["SEG_FICTICIO_B"])
        self.assertEqual(self.repo["file_load_control"].get_last_load(PT).usuario, "beto.ficticio")

    def test_cargue_fallido_no_borra_nada(self):
        self.load([s.sse_row(), s.sse_row(d="DESTINO_FICTICIO_2")])
        before = s.snapshot(self.repo, PT)
        r = self.load([s.sse_row(sg="NO_EXISTE")])
        self.assertFalse(r.ok)
        self.assertEqual(s.snapshot(self.repo, PT), before)

    def test_caida_a_mitad_del_cargue_no_deja_cambios(self):
        self.load([s.sse_row()])
        before = s.snapshot(self.repo, PT)
        self.repo[PT].fail_on_replace = True
        with self.assertRaises(AppError) as ctx:
            self.load([s.sse_row(sg="SEG_FICTICIO_C")])
        self.assertEqual(ctx.exception.code, "DB_WRITE_ERROR")
        self.assertEqual(s.snapshot(self.repo, PT), before)

    def test_catalogos_s114_3_los_valida_el_sp_con_una_lista_unica(self):
        # el SP responde con el primer paso que falla (7: segmentos especiales), sin errores por fila
        r = self.load([s.sse_row(se="NO_EXISTE", sg="SEG_X", d="DEST_X"), s.sse_row(se="otro_no_existe")])
        self.assertEqual(s.codes(r), ["VALIDATION_ERROR"])
        self.assertEqual(r.errors[0]["mensaje"], sp.MSG_NO_SEGMENTOS_ESPECIALES + "NO_EXISTE, otro_no_existe")
        self.assertEqual((r.errors[0]["fila"], r.errors[0]["columna"]), (None, None))
        self.assertEqual(self.repo["file_load_control"].get_loads(PT)[-1].resultado, "RECHAZADO")

    def test_pasos_7_y_8_segmento_y_destino_en_ese_orden(self):
        r = self.load([s.sse_row(sg="SEG_X", d="DEST_X")])
        self.assertEqual(r.errors[0]["mensaje"], sp.MSG_NO_SEGMENTOS + "SEG_X")
        r = self.load([s.sse_row(d="DEST_X"), s.sse_row(d="DEST_Y")])
        self.assertEqual(r.errors[0]["mensaje"], sp.MSG_NO_DESTINOS + "DEST_X, DEST_Y")

    def test_catalogo_sin_distinguir_mayusculas_y_guarda_escritura_del_catalogo(self):
        r = self.load([s.sse_row(sg="seg_ficticio_a")])
        self.assertTrue(r.ok, r.errors)
        self.assertEqual(s.snapshot(self.repo, PT)[0]["segmento"], "SEG_FICTICIO_A")

    def test_catalogo_se_lee_del_repositorio(self):
        self.repo[PT].catalogs.destinos.append("DESTINO_NUEVO")
        self.assertTrue(self.load([s.sse_row(d="DESTINO_NUEVO")]).ok)

    def test_campo_obligatorio_lo_valida_la_entidad_con_el_numero_de_fila(self):
        # la entidad rechaza antes del SP; el SP sigue validando los obligatorios (ver test_orden_de_los_pasos_del_sp)
        r = self.load([s.sse_row(), s.sse_row(estado=None)])
        self.assertEqual(s.codes(r), ["VALIDATION_ERROR"])
        self.assertEqual((r.errors[0]["mensaje"], r.errors[0]["fila"], r.errors[0]["columna"]),
                         ("Error en la fila 3: El campo 'estado' es obligatorio.", 3, "ESTADO"))

    def test_tasa_invalida_o_negativa_la_valida_la_entidad(self):
        for tasa in ("abc", -1, "-0,5"):
            r = self.load([s.sse_row(tasa=tasa)])
            self.assertEqual((s.codes(r), r.errors[0]["mensaje"]),
                             (["VALIDATION_ERROR"], "Error en la fila 2: El campo 'tasa_especial_mv' debe ser un número mayor o igual a cero."), tasa)
            self.assertEqual(r.errors[0]["columna"], "TASA ESPECIAL MV")

    def test_tasa_acepta_porcentaje_y_coma_sin_convertir(self):
        r = self.load([s.sse_row(tasa="1.5%"), s.sse_row(tasa="2,25", d="DESTINO_FICTICIO_2")])
        self.assertTrue(r.ok, r.errors)
        self.assertEqual(sorted(str(x["tasa_especial_mv"]) for x in s.snapshot(self.repo, PT)), ["1.5000", "2.2500"])

    def test_sin_llave_unica_no_hay_mensaje_de_duplicado(self):
        r = self.load([s.sse_row(), s.sse_row()])
        self.assertTrue(r.ok, r.errors)
        self.assertEqual(r.loaded, 2)

    def test_orden_de_los_pasos_del_sp(self):
        # sin registros < obligatorios < rango < catalogos
        run = lambda items, truncate=True: sp.run(json.dumps(items), truncate, segmentos_especiales=["A"], segmentos=["B"], destinos=["C"],
                                                  table=[], now=None)[0]
        good = {"SegmentoEspecial": "a", "Segmento": "b", "Destino": "c", "SeguroCuotaProtegida": "SI", "SeguroViveLaVida": "NO",
                "TasaEspecialMv": "1", "FechaVigencia": "2026-01-01", "Estado": "ACTIVO"}
        self.assertEqual(sp.run("no es json", True, segmentos_especiales=[], segmentos=[], destinos=[], table=[], now=None)[0].message, sp.MSG_JSON)
        self.assertEqual(run([]).message, sp.MSG_EMPTY)
        self.assertEqual(run([dict(good, Estado=None, TasaEspecialMv="-1", Destino="x")]).message, sp.MSG_REQUIRED)
        self.assertEqual(run([dict(good, TasaEspecialMv="-1", Destino="x")]).message, sp.MSG_TASA)
        self.assertEqual(run([dict(good, Destino="x")]).message, sp.MSG_NO_DESTINOS + "x")
        ok = run([good])
        self.assertEqual((ok.ok, ok.message, ok.insertados, ok.actualizados, ok.afectados), (True, None, 1, 0, 1))

    def test_truncate_cero_agrega_sin_borrar_y_omite_filas_identicas(self):
        table = []
        item = {"SegmentoEspecial": "SEG_ESPECIAL_FICTICIO_1", "Segmento": "SEG_FICTICIO_A", "Destino": "DESTINO_FICTICIO_1",
                "SeguroCuotaProtegida": "SI", "SeguroViveLaVida": "NO", "TasaEspecialMv": "0.9", "FechaVigencia": "2026-12-01", "Estado": "ACTIVO"}
        cats = dict(segmentos_especiales=["SEG_ESPECIAL_FICTICIO_1"], segmentos=["SEG_FICTICIO_A"], destinos=["DESTINO_FICTICIO_1"])
        res, table = sp.run(json.dumps([item]), False, table=table, now=None, **cats)
        self.assertEqual(res.insertados, 1)
        res, table = sp.run(json.dumps([item, dict(item, Estado="INACTIVO")]), False, table=table, now=None, **cats)
        self.assertEqual((res.insertados, len(table)), (1, 2))
        res, table = sp.run(json.dumps([item]), True, table=table, now=None, **cats)
        self.assertEqual((res.insertados, len(table)), (1, 1))

    def test_columna_faltante_y_adicional(self):
        r = s.load(self.repo, PT, s.xlsx([s.sse_row()[:7]], s.SSE_COLS[:7]))
        self.assertEqual(s.codes(r), ["VALIDATION_ERROR"])
        self.assertIn("Faltan columnas obligatorias", r.errors[0]["mensaje"])
        r = s.load(self.repo, PT, s.xlsx([s.sse_row() + ["x"]], s.SSE_COLS + ["EXTRA"]))
        self.assertTrue(r.ok, r.errors)

    def test_archivo_no_xlsx(self):
        self.assertEqual(s.codes(s.load(self.repo, PT, b"no es un excel")), ["PARSE_ERROR"])


class GridTest(unittest.TestCase):
    def setUp(self):
        self.repo = s.make_repos()
        r = s.load(self.repo, PT, s.fixture("tasas_segmentos_especiales_valido.xlsx"))
        self.assertTrue(r.ok, r.errors)

    def get(self, **q):
        return s.get_params(self.repo, PT, **q)

    def test_10_por_pagina(self):
        self.assertEqual([len(self.get(page=p)["items"]) for p in (1, 2, 3)], [10, 10, 4])
        self.assertEqual(self.get()["total_pages"], 3)
        self.assertEqual(self.get()["nombre"], "Tasas segmentos especiales")

    def test_orden_ascendente_por_los_5_campos(self):
        rows = s.snapshot(self.repo, PT)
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
        with self.assertRaises(InvalidRequest):
            self.get(page="0")

    def test_tasa_se_entrega_como_texto_decimal(self):
        self.assertIsInstance(self.get()["items"][0]["tasa_especial_mv"], str)


class FixturesTest(unittest.TestCase):
    def run_file(self, name):
        return s.load(s.make_repos(), PT, s.fixture(name))

    def test_valido(self):
        self.assertEqual(self.run_file("tasas_segmentos_especiales_valido.xlsx").loaded, 24)

    def test_fuera_de_catalogo(self):
        r = self.run_file("tasas_segmentos_especiales_fuera_de_catalogo.xlsx")
        self.assertEqual(s.codes(r), ["VALIDATION_ERROR"])
        self.assertEqual(r.errors[0]["mensaje"], sp.MSG_NO_SEGMENTOS_ESPECIALES + "NO_EXISTE")

    def test_columna_faltante(self):
        self.assertEqual(s.codes(self.run_file("tasas_segmentos_especiales_columna_faltante.xlsx")), ["VALIDATION_ERROR"])


class HttpTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = local_runner_ola4.serve(s.make_repos(), port=0)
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
