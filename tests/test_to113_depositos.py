"""HU TO_113: vista del ultimo cargue del parametro % disponibilidad de depositos actuales (valor unico)."""
import json
import os
import threading
import unittest
import urllib.error
import urllib.request
from datetime import datetime, timezone
from unittest import mock

import support as s
import config
import dependencies
from api import opex_home_loan_controller as handlers
from domain.entities.currentDepositsPercentageAv import CurrentDepositsPercentageAv
from infrastructure.repositories.generic_single_table_repository import GenericSingleTableRepository
from infrastructure.repositories.in_memory_generic_single_table_repository import InMemoryGenericSingleTableRepository
from infrastructure.repositories.in_memory_opex_home_loan_repository import InMemoryOpexHomeLoanRepository
import local_runner

PT = config.DEPOSITS_PARAM_TYPE


class DepositosTest(unittest.TestCase):
    def setUp(self):
        self.t = [datetime(2026, 12, 17, 10, 0, 0, tzinfo=timezone.utc)]
        self.repo = dependencies.build_repositories()[PT]
        self.repo.clock = lambda: self.t[0]
        self.repos = {PT: self.repo}

    def get(self):
        return handlers.get_params(self.repos, {"paramType": PT})

    def save(self, valor, user="ana.ficticia"):
        return handlers.save_param(self.repos, {"paramType": PT}, {"x-usuario": user}, json.dumps({"valor": valor}).encode())

    def test_sin_cargues_no_inventa_valor(self):
        st, r = self.get()
        self.assertEqual(st, 200)
        self.assertIsNone(r["ultimo_cargue"])
        self.assertEqual(r["mensaje"], config.DEPOSITS_NO_LOADS_MESSAGE)

    def test_vista_del_ultimo_cargue_fecha_usuario_valor(self):
        self.assertEqual(self.save("35.5")[0], 200)
        st, r = self.get()
        self.assertEqual(r["ultimo_cargue"], {"usuario": "ana.ficticia", "fecha_hora": "2026-12-17T10:00:00Z", "valor": "35.5"})
        self.assertNotIn("mensaje", r)

    def test_muestra_siempre_el_ultimo_valor_guardado(self):
        self.save("10", user="u1")
        self.t[0] = datetime(2026, 12, 18, 8, 30, 0, tzinfo=timezone.utc)
        self.save("40.25", user="u2")
        last = self.get()[1]["ultimo_cargue"]
        self.assertEqual((last["usuario"], last["fecha_hora"], last["valor"]), ("u2", "2026-12-18T08:30:00Z", "40.25"))

    def test_guardado_invalido_no_cambia_la_vista(self):
        self.save("20")
        for bad in ("abc", "101", "-1", "10.12345", "", True):
            st, r = self.save(bad)
            self.assertEqual(st, 422, bad)
        self.assertEqual(self.get()[1]["ultimo_cargue"]["valor"], "20")

    def test_interruptor_de_la_regla_sustituta(self):
        with mock.patch.dict(os.environ, {"DEPOSITS_VALIDATE_RANGE": "0"}):
            self.assertEqual(self.save("250")[0], 200)
            self.assertEqual(self.save("abc")[0], 422)

    def test_cuerpo_invalido_y_tipo_no_soportado(self):
        self.assertEqual(handlers.save_param(self.repos, {"paramType": PT}, {}, b"{")[0], 400)
        self.assertEqual(handlers.save_param(self.repos, {"paramType": PT}, {}, b"{}")[0], 400)
        self.assertEqual(handlers.save_param(self.repos, {"paramType": "opex_vivienda"}, {}, b"{}")[0], 400)
        self.assertEqual(handlers.get_params(self.repos, {"paramType": "otro"})[0], 400)

    def test_sin_criterios_de_orden_ni_paginacion(self):
        st, r = self.get()
        self.assertNotIn("items", r)

    def test_opex_vivienda_del_piloto_no_cambia(self):
        repos = {"opex_vivienda": InMemoryOpexHomeLoanRepository(), PT: self.repo}
        s.load(repos["opex_vivienda"], s.xlsx([s.row()]))
        st, r = handlers.get_params(repos, {"paramType": "opex_vivienda"})
        self.assertEqual((st, r["total"]), (200, 1))
        # y el repositorio unico del piloto sigue aceptandose
        self.assertEqual(handlers.get_params(repos["opex_vivienda"], {"paramType": "opex_vivienda"})[0], 200)

    def test_sql_usa_la_vista_y_la_tabla_de_sandbox(self):
        calls = []

        class Cur:
            def execute(self, sql, params=()):
                calls.append((sql, list(params)))
                return self

            def fetchall(self):
                if "COUNT" in calls[-1][0]:
                    return [(1,)]
                return [(7, "12.5", "ana", datetime(2026, 12, 17, 10, 0, 0))]

        class Cn:
            def __enter__(self): return self
            def __exit__(self, *a): return False
            def cursor(self): return Cur()

        repo = GenericSingleTableRepository(
            table=config.DEPOSITS_TABLE, source=config.DEPOSITS_VIEW, entity=CurrentDepositsPercentageAv,
            columns=config.DEPOSITS_COLUMNS, default_order=("id",), order_attr="id",
            insert_attrs=("valor", "usuario_cargue"), connect=lambda: Cn())
        out = repo.save(CurrentDepositsPercentageAv(valor=__import__("decimal").Decimal("12.5"), usuario_cargue="ana"))
        self.assertEqual(calls[0][0], "INSERT INTO ADMMPP.TBL_PORC_DEPOSITOS_ACT_SANDBOX (NUM_VALOR, STR_USUARIO_CARGUE) VALUES (?, ?)")
        self.assertEqual(calls[0][1], ["12.5", "ana"])
        page_sql = calls[-1][0]
        self.assertIn("FROM ADMMPP_PR.VW_PORC_DEPOSITOS_ACT ", page_sql)
        self.assertNotIn("TOP", page_sql)  # la vista no limita filas: el ultimo cargue es OFFSET 0 FETCH 1 en orden descendente
        self.assertIn("ORDER BY NUM_ID_CARGUE DESC OFFSET ? ROWS FETCH NEXT ? ROWS ONLY", page_sql)
        self.assertEqual(calls[-1][1], [0, 1])
        self.assertEqual((out.usuario_cargue, out.id), ("ana", 7))


class HttpDepositosTest(unittest.TestCase):
    def test_flujo_http(self):
        srv = local_runner.serve(port=0)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        base = "http://127.0.0.1:%d/api/" % srv.server_address[1]
        try:
            def call(method, path, body=None):
                req = urllib.request.Request(base + path, data=body, method=method, headers={"X-Usuario": "ana.http", "Content-Type": "application/json"})
                try:
                    with urllib.request.urlopen(req) as resp:
                        return resp.status, json.loads(resp.read())
                except urllib.error.HTTPError as exc:
                    return exc.code, json.loads(exc.read())
            q = "?paramType=" + PT
            self.assertIsNone(call("GET", "get-params" + q)[1]["ultimo_cargue"])
            self.assertEqual(call("POST", "save-param" + q, b'{"valor": "33.3"}')[0], 200)
            self.assertEqual(call("POST", "save-param" + q, b'{"valor": "300"}')[0], 422)
            last = call("GET", "get-params" + q)[1]["ultimo_cargue"]
            self.assertEqual((last["usuario"], last["valor"]), ("ana.http", "33.3"))
            req = urllib.request.Request("http://127.0.0.1:%d/sandbox/reset" % srv.server_address[1], data=b"", method="POST")
            urllib.request.urlopen(req)
            self.assertIsNone(call("GET", "get-params" + q)[1]["ultimo_cargue"])
        finally:
            srv.shutdown()
            srv.server_close()


if __name__ == "__main__":
    unittest.main()
