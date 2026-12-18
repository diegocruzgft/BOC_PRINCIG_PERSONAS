"""Los 6 Excel generados contra el caso de uso, y los 3 endpoints por HTTP real contra el runner local."""
import base64
import json
import threading
import unittest
import urllib.error
import urllib.request

import support as s
from infrastructure.repositories.in_memory_viv_opex_repository import InMemoryVivOpexRepository
import local_runner


class FixturesTest(unittest.TestCase):
    def run_file(self, name):
        return s.load(InMemoryVivOpexRepository(), s.fixture(name))

    def test_valido(self):
        r = self.run_file("opex_vivienda_valido.xlsx")
        self.assertTrue(r.ok, r.errors)
        self.assertEqual(r.loaded, 36)

    def test_duplicados(self):
        r = self.run_file("opex_vivienda_duplicados.xlsx")
        self.assertEqual(s.codes(r), ["LLAVE_DUPLICADA"])
        self.assertTrue(r.errors[0]["mensaje"].startswith("El registro que intenta cargar ya existe para la llave Segmento="))
        self.assertIn(", Línea=", r.errors[0]["mensaje"])

    def test_columna_faltante(self):
        self.assertEqual(s.codes(self.run_file("opex_vivienda_columna_faltante.xlsx")), ["VALIDATION_ERROR"])   # ola2: ExcelValidator genérico

    def test_columna_adicional(self):
        r = self.run_file("opex_vivienda_columna_adicional.xlsx")
        self.assertTrue(r.ok, r.errors)
        self.assertEqual(r.loaded, 5)

    def test_fuera_de_rango(self):
        r = self.run_file("opex_vivienda_fuera_de_rango.xlsx")
        # la entidad VivOpex valida fila por fila y para en la primera con error: fila 2 con OPEX 101
        self.assertEqual(s.codes(r), ["VALIDATION_ERROR"])
        self.assertEqual(r.errors[0]["mensaje"], "Error en la fila 2: El campo 'opex_ea' debe estar entre 0% y 100%.")

    def test_columna_duplicada(self):
        self.assertEqual(s.codes(self.run_file("opex_vivienda_columna_duplicada.xlsx")), ["VALIDATION_ERROR"])   # ola2: ExcelValidator genérico


class HttpRunnerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = local_runner.serve({"opex_vivienda": InMemoryVivOpexRepository()}, port=0)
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

    def multipart(self, name, data):
        b = "----sandbox"
        body = (("--%s\r\nContent-Disposition: form-data; name=\"file\"; filename=\"%s\"\r\nContent-Type: application/octet-stream\r\n\r\n" % (b, name)).encode()
                + data + ("\r\n--%s--\r\n" % b).encode())
        return body, {"Content-Type": "multipart/form-data; boundary=" + b, "X-Usuario": "ana.http"}

    def test_flujo_completo(self):
        q = "?paramType=opex_vivienda"
        body, h = self.multipart("dup.xlsx", s.fixture("opex_vivienda_duplicados.xlsx"))
        st, out = self.call("POST", "/api/load-params" + q, body, h)
        self.assertEqual(st, 422)
        self.assertIn("ya existe para la llave Segmento=", out["errores"][0]["mensaje"])
        self.assertEqual(self.call("GET", "/api/get-params" + q)[1]["total"], 0)

        body, h = self.multipart("ok.xlsx", s.fixture("opex_vivienda_valido.xlsx"))
        st, out = self.call("POST", "/api/load-params" + q, body, h)
        self.assertEqual((st, out["registros_cargados"]), (200, 36))
        st, grid = self.call("GET", "/api/get-params" + q + "&page=2&segmento=SEG_FICTICIO_A")
        self.assertEqual((st, grid["total"], len(grid["items"]), grid["ultimo_cargue"]["usuario"]), (200, 12, 2, "ana.http"))

        payload = json.dumps({"fileName": "b64.xlsx", "contentBase64": base64.b64encode(s.fixture("opex_vivienda_columna_adicional.xlsx")).decode()}).encode()
        st, out = self.call("POST", "/api/load-params" + q, payload, {"Content-Type": "application/json"})
        self.assertEqual((st, out["registros_cargados"]), (200, 5))
        self.assertEqual(self.call("GET", "/api/get-params" + q)[1]["total"], 5)   # reemplazo total
        self.assertEqual(self.call("GET", "/api/get-audit" + q)[0], 400)            # la HU no exige auditoria: no hay get-audit

    def test_sin_endpoints_de_edicion_ni_borrado(self):
        for method in ("PUT", "DELETE", "PATCH"):
            req = urllib.request.Request(self.base + "/api/get-params?paramType=opex_vivienda", method=method)
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                urllib.request.urlopen(req)
            self.assertIn(ctx.exception.code, (404, 501))

    def test_cuerpo_invalido_es_400(self):
        st, _ = self.call("POST", "/api/load-params?paramType=opex_vivienda", b"{", {"Content-Type": "application/json"})
        self.assertEqual(st, 400)


if __name__ == "__main__":
    unittest.main()
