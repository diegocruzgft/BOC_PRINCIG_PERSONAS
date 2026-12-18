"""HU-VIV_020 RP Actual Vivienda: validaciones (estructura, rangos, duplicado S0, escala S020-2, ponderacion S020-3,
Piso<=Techo S020-6 apagada), banderas, consulta (CA1, CA3, CA4), reemplazo total, Excel ficticios y HTTP real."""
import json
import os
import threading
import unittest
import urllib.error
import urllib.request
from decimal import Decimal
from unittest import mock

import support as s
import config
import local_runner
from api import opex_home_loan_controller as handlers
from application.use_cases.load_current_weighted_profitability_home_loan_params_use_case import (
    LoadCurrentWeightedProfitabilityHomeLoanParamsUseCase, check_escala, parse_pct, validate_file)
from infrastructure.repositories.in_memory_current_weighted_profitability_home_loan_repository import \
    InMemoryCurrentWeightedProfitabilityHomeLoanRepository as InMemoryRpActualRepository
from infrastructure.repositories.in_memory_opex_home_loan_repository import InMemoryOpexHomeLoanRepository
from xlsx_writer import build_xlsx
from fixtures.generate_fixtures_rp_actual import COLS

S1, L1, C1, R1 = "SEG_FICTICIO_A", "LINEA_FICTICIA_1", "CLUSTER_FICTICIO_1", "RANGO_CLUSTER_FICTICIO_A"


def rrow(seg=S1, lin=L1, rango=0, cl=C1, rc=R1, piso=-5, techo=5, pa=60, pn=40):
    return [seg, lin, rango, cl, rc, piso, techo, pa, pn]


def rxlsx(rows, header=COLS):
    return build_xlsx([header] + rows)


def run(data, repo=None, user="ana.ficticia"):
    repo = repo or InMemoryRpActualRepository()
    return LoadCurrentWeightedProfitabilityHomeLoanParamsUseCase(repo).execute(data, "t.xlsx", user)


def flags_env(**kw):
    return mock.patch.dict(os.environ, {"RP_ACTUAL_FLAGS_JSON": json.dumps(kw)})


class ParsePctTest(unittest.TestCase):
    def test_formatos(self):
        for v, exp in ((12.5, "12.5"), ("12.5", "12.5"), ("12.5%", "12.5"), (5, "5"), ("-100", "-100")):
            self.assertEqual(parse_pct(v, Decimal(-100), Decimal(100), 4)[0], Decimal(exp))

    def test_rechazos(self):
        for v in ("12,5", "abc", True, None, "", 101, -100.1, 1.23456):
            self.assertIsNotNone(parse_pct(v, Decimal(-100), Decimal(100), 4)[1], v)


class EstructuraTest(unittest.TestCase):
    def test_columna_faltante_y_duplicada_y_adicional(self):
        self.assertEqual(s.codes(run(rxlsx([rrow()[:8]], COLS[:8]))), ["COLUMNA_FALTANTE"])
        self.assertEqual(s.codes(run(rxlsx([rrow() + [1]], COLS + ["Techo_RP_actual"]))), ["COLUMNA_DUPLICADA"])
        r = run(rxlsx([rrow() + ["x"]], COLS + ["Comentario"]))
        self.assertTrue(r.ok, r.errors)

    def test_archivo_vacio_sin_registros_y_no_xlsx(self):
        self.assertEqual(s.codes(run(rxlsx([]))), ["ESTRUCTURA_INVALIDA"])
        self.assertEqual(s.codes(run(b"no es un xlsx")), ["ESTRUCTURA_INVALIDA"])

    def test_valor_ausente_y_fuera_de_catalogo(self):
        r = run(rxlsx([rrow(seg="NO_EXISTE", cl="CL_X", rc="RC_X", pa=None)]))
        self.assertEqual(sorted(s.codes(r)), ["FUERA_DE_CATALOGO"] * 3 + ["VALOR_AUSENTE"])

    def test_catalogos_vienen_del_repositorio(self):
        repo = InMemoryRpActualRepository(clusters=["OTRO"], rangos_cluster=["RX"])
        self.assertTrue(run(rxlsx([rrow(cl="otro", rc="rx")]), repo).ok)  # sin distinguir mayusculas
        self.assertEqual(repo.get_all({}, 1, 10)[0][0].cluster, "OTRO")  # se guarda la escritura del catalogo


class RangosTest(unittest.TestCase):  # S020-5
    def test_limites_del_rango_inferior(self):
        self.assertTrue(run(rxlsx([rrow(rango=-9999999999)])).ok)
        self.assertTrue(run(rxlsx([rrow(rango=100)])).ok)
        self.assertEqual(s.codes(run(rxlsx([rrow(rango=-10000000000)]))), ["VALOR_INVALIDO"])
        self.assertEqual(s.codes(run(rxlsx([rrow(rango=100.0001)]))), ["VALOR_INVALIDO"])

    def test_otros_campos(self):
        for kw in (dict(piso=-101), dict(piso=101), dict(techo=-1), dict(techo=100.5), dict(pa=101, pn=-1), dict(rango=1.23456), dict(techo="abc")):
            self.assertIn("VALOR_INVALIDO", s.codes(run(rxlsx([rrow(**kw)]))), kw)
        self.assertTrue(run(rxlsx([rrow(piso=-100, techo=100, rango="-12.5%")])).ok)

    def test_rango_configurable(self):
        with flags_env(rango_inferior_min="-100"):
            self.assertEqual(s.codes(run(rxlsx([rrow(rango=-101)]))), ["VALOR_INVALIDO"])


class DuplicadoTest(unittest.TestCase):  # CA2 + S0
    def test_mensaje_con_los_5_campos(self):
        r = run(rxlsx([rrow(rango=-2.5), rrow(rango=-2.5)]))
        self.assertEqual(s.codes(r), ["LLAVE_DUPLICADA"])
        self.assertEqual(r.errors[0]["fila"], 3)
        self.assertEqual(r.errors[0]["mensaje"],
                         "El registro que intenta cargar ya existe para la llave %s - %s - -2.5 - %s - %s" % (S1, L1, C1, R1))

    def test_la_llave_incluye_cada_campo(self):
        base = rrow(rango=5)
        for other in (rrow(seg="SEG_FICTICIO_B", rango=5), rrow(lin="LINEA_FICTICIA_2", rango=5),
                      rrow(cl="CLUSTER_FICTICIO_2", rango=5), rrow(rc="RANGO_CLUSTER_FICTICIO_B", rango=5)):
            with flags_env(escala_agrupar_por=["segmento", "linea", "cluster", "rango_cluster"]):
                self.assertTrue(run(rxlsx([base, other])).ok, other)

    def test_duplicado_sin_distinguir_mayusculas_y_decimales_equivalentes(self):
        r = run(rxlsx([rrow(rango=5), rrow(seg=S1.lower(), rango="5.0")]))
        self.assertEqual(s.codes(r), ["LLAVE_DUPLICADA"])


class EscalaTest(unittest.TestCase):  # S020-2
    def test_orden_del_archivo_no_importa(self):
        rows = [rrow(rango=r) for r in (30, -10, 20, 0, 10)]
        self.assertTrue(run(rxlsx(rows)).ok)

    def test_repetido_en_mismo_cluster_y_rango_cluster_se_rechaza(self):
        r = run(rxlsx([rrow(rango=10), rrow(rango=30), rrow(seg="SEG_FICTICIO_B", rango=10)]))
        self.assertEqual(s.codes(r), ["ESCALA_RANGO_REPETIDO"])
        self.assertEqual(r.errors[0]["fila"], 4)
        self.assertIn("filas 2 y 4", r.errors[0]["mensaje"])

    def test_mismo_rango_en_otro_cluster_o_rango_cluster_es_valido(self):
        rows = [rrow(rango=10), rrow(cl="CLUSTER_FICTICIO_2", rango=10), rrow(rc="RANGO_CLUSTER_FICTICIO_B", rango=10)]
        self.assertTrue(run(rxlsx(rows)).ok)

    def test_bandera_desactiva_escala(self):
        rows = [rrow(rango=10), rrow(seg="SEG_FICTICIO_B", rango=10)]
        with flags_env(escala_estricta=False):
            self.assertTrue(run(rxlsx(rows)).ok)

    def test_bandera_agrupa_tambien_por_segmento_y_linea(self):
        rows = [rrow(rango=10), rrow(seg="SEG_FICTICIO_B", rango=10)]
        with flags_env(escala_agrupar_por=["segmento", "linea", "cluster", "rango_cluster"]):
            self.assertTrue(run(rxlsx(rows)).ok)

    def test_check_escala_pura(self):
        mk = lambda f, v: (f, {"rango_inferior": Decimal(v), "cluster": "C", "rango_cluster": "R"})  # noqa: E731
        self.assertEqual(check_escala([mk(2, 1), mk(3, 2)], ["cluster", "rango_cluster"], True), [])
        self.assertEqual(len(check_escala([mk(2, 1), mk(3, 1), mk(4, 1)], ["cluster", "rango_cluster"], True)), 2)
        self.assertEqual(check_escala([mk(2, 1), mk(3, 1)], ["cluster", "rango_cluster"], False), [])

    def test_fila_duplicada_de_llave_no_genera_ademas_error_de_escala(self):
        self.assertEqual(s.codes(run(rxlsx([rrow(rango=10), rrow(rango=10)]))), ["LLAVE_DUPLICADA"])


class PonderacionTest(unittest.TestCase):  # S020-3
    def test_suma_100(self):
        self.assertTrue(run(rxlsx([rrow(pa=0, pn=100), rrow(rango=1, pa=100, pn=0), rrow(rango=2, pa=33.3333, pn=66.6667)])).ok)

    def test_tolerancia_0_0001(self):
        self.assertTrue(run(rxlsx([rrow(pa=60, pn=40.0001)])).ok)    # 100.0001 dentro
        self.assertTrue(run(rxlsx([rrow(pa=60, pn=39.9999)])).ok)    # 99.9999 dentro
        r = run(rxlsx([rrow(pa=60, pn=40.0002)]))                    # 100.0002 fuera
        self.assertEqual(s.codes(r), ["PONDERACION_NO_SUMA_100"])

    def test_informa_la_fila(self):
        r = run(rxlsx([rrow(rango=1), rrow(rango=2, pa=60, pn=30), rrow(rango=3)]))
        self.assertEqual([(e["codigo"], e["fila"]) for e in r.errors], [("PONDERACION_NO_SUMA_100", 3)])
        self.assertIn("Parametro_ponderacion_portafolio_actual", r.errors[0]["mensaje"])

    def test_bandera_y_tolerancia_configurables(self):
        with flags_env(ponderacion_tolerancia="1"):
            self.assertTrue(run(rxlsx([rrow(pa=60, pn=40.5)])).ok)
        with flags_env(validar_ponderacion=False):
            self.assertTrue(run(rxlsx([rrow(pa=10, pn=10)])).ok)


class PisoTechoTest(unittest.TestCase):  # S020-6
    def test_apagada_por_defecto(self):
        self.assertTrue(run(rxlsx([rrow(piso=50, techo=10)])).ok)

    def test_activable(self):
        with flags_env(validar_piso_le_techo=True):
            self.assertEqual(s.codes(run(rxlsx([rrow(piso=50, techo=10)]))), ["PISO_MAYOR_TECHO"])
            self.assertTrue(run(rxlsx([rrow(piso=10, techo=10)])).ok)


class CargueYConsultaTest(unittest.TestCase):
    def setUp(self):
        self.repo = InMemoryRpActualRepository()

    def test_reemplazo_total_y_rechazo_no_cambia_nada(self):
        self.assertEqual(run(s.fixture("rp_actual_valido.xlsx"), self.repo).loaded, 36)
        antes = self.repo.get_all({}, 1, 1000)[0]
        r = run(s.fixture("rp_actual_ponderacion.xlsx"), self.repo)
        self.assertFalse(r.ok)
        self.assertEqual(self.repo.get_all({}, 1, 1000)[0], antes)
        r = run(s.fixture("rp_actual_columna_adicional.xlsx"), self.repo)
        self.assertEqual((r.loaded, r.replaced), (5, 36))
        self.assertEqual(self.repo.get_all({}, 1, 1000)[1], 5)

    def test_fallo_del_repositorio_deja_todo_igual(self):
        run(s.fixture("rp_actual_valido.xlsx"), self.repo)
        self.repo.fail_on_replace = True
        r = run(s.fixture("rp_actual_columna_adicional.xlsx"), self.repo)
        self.assertEqual(s.codes(r), ["ERROR_REPOSITORIO"])
        self.assertEqual(self.repo.get_all({}, 1, 1000)[1], 36)

    def grid(self, **q):
        return handlers.get_params(self.repo, dict(paramType=config.CWP_PARAM_TYPE, **q))

    def test_paginacion_orden_filtros_ultimo_cargue(self):
        self.assertIsNone(self.grid()[1]["ultimo_cargue"])
        run(s.fixture("rp_actual_valido.xlsx"), self.repo, user="ana.ficticia")
        pages = [self.grid(page=str(p))[1] for p in (1, 2, 3, 4)]
        self.assertEqual([len(p["items"]) for p in pages], [10, 10, 10, 6])
        self.assertEqual(pages[0]["total_pages"], 4)
        items = [i for p in pages for i in p["items"]]
        key = [(i["segmento"], i["linea"], Decimal(i["rango_inferior"])) for i in items]
        self.assertEqual(key, sorted(key))  # CA4
        self.assertEqual(pages[0]["ultimo_cargue"]["usuario"], "ana.ficticia")
        self.assertEqual(self.grid(cluster="cluster_ficticio_1")[1]["total"], 18)
        self.assertEqual(self.grid(rango_cluster="_B")[1]["total"], 18)
        self.assertEqual(self.grid(segmento="SEG_FICTICIO_A", linea="1", cluster="2", rango_cluster="_A")[1]["total"], 2)
        self.assertEqual(self.grid(page="0")[0], 400)

    def test_valores_se_muestran_sin_ceros_sobrantes(self):
        run(rxlsx([rrow(rango=-5.5, piso=-1, techo=10, pa=60, pn=40)]), self.repo)
        it = self.grid()[1]["items"][0]
        self.assertEqual((it["rango_inferior"], it["piso"], it["techo"], it["pond_actual"], it["pond_nuevo"]),
                         ("-5.5", "-1", "10", "60", "40"))

    def test_orden_numerico_no_textual(self):
        run(rxlsx([rrow(rango=r) for r in (100, -9999999999, 9, -20, 10)]), self.repo)
        self.assertEqual([i["rango_inferior"] for i in self.grid()[1]["items"]], ["-9999999999", "-20", "9", "10", "100"])


class FixturesTest(unittest.TestCase):
    def go(self, name):
        return run(s.fixture(name))

    def test_valido(self):
        r = self.go("rp_actual_valido.xlsx")
        self.assertTrue(r.ok, r.errors)
        self.assertEqual(r.loaded, 36)

    def test_duplicados(self):
        r = self.go("rp_actual_duplicados.xlsx")
        self.assertEqual([(e["codigo"], e["fila"]) for e in r.errors], [("LLAVE_DUPLICADA", 6)])

    def test_columnas(self):
        self.assertEqual(s.codes(self.go("rp_actual_columna_faltante.xlsx")), ["COLUMNA_FALTANTE"])
        self.assertEqual(s.codes(self.go("rp_actual_columna_duplicada.xlsx")), ["COLUMNA_DUPLICADA"])
        r = self.go("rp_actual_columna_adicional.xlsx")
        self.assertTrue(r.ok, r.errors)
        self.assertEqual(r.loaded, 5)

    def test_escala_repetida(self):
        r = self.go("rp_actual_escala_repetida.xlsx")
        self.assertEqual([(e["codigo"], e["fila"]) for e in r.errors], [("ESCALA_RANGO_REPETIDO", 4)])

    def test_ponderacion(self):
        r = self.go("rp_actual_ponderacion.xlsx")
        self.assertEqual([(e["codigo"], e["fila"]) for e in r.errors], [("PONDERACION_NO_SUMA_100", 2), ("PONDERACION_NO_SUMA_100", 4)])

    def test_fuera_de_rango(self):
        r = self.go("rp_actual_fuera_de_rango.xlsx")
        self.assertEqual([e["fila"] for e in r.errors], [2, 3, 5, 6, 6, 7, 8])  # la fila 4 (-9999999999) es valida
        self.assertEqual(set(s.codes(r)), {"VALOR_INVALIDO"})

    def test_validate_file_es_pura(self):
        recs, errs = validate_file(s.fixture("rp_actual_valido.xlsx"), InMemoryRpActualRepository().get_catalogs())
        self.assertEqual((len(recs), errs), (36, []))


class HttpTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = local_runner.serve({"opex_vivienda": InMemoryOpexHomeLoanRepository(), config.CWP_PARAM_TYPE: InMemoryRpActualRepository()}, port=0)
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
        b = "----sandbox"
        body = (("--%s\r\nContent-Disposition: form-data; name=\"file\"; filename=\"%s\"\r\n\r\n" % (b, name)).encode()
                + s.fixture(name) + ("\r\n--%s--\r\n" % b).encode())
        return self.call("POST", "/api/load-params?paramType=rp_actual_vivienda", body,
                         {"Content-Type": "multipart/form-data; boundary=" + b, "X-Usuario": "ana.http"})

    def test_flujo_y_aislamiento_con_opex(self):
        q = "?paramType=rp_actual_vivienda"
        st, out = self.upload("rp_actual_ponderacion.xlsx")
        self.assertEqual(st, 422)
        self.assertEqual(out["errores"][0]["fila"], 2)
        st, out = self.upload("rp_actual_valido.xlsx")
        self.assertEqual((st, out["registros_cargados"]), (200, 36))
        st, grid = self.call("GET", "/api/get-params" + q + "&page=4")
        self.assertEqual((st, len(grid["items"]), grid["ultimo_cargue"]["usuario"]), (200, 6, "ana.http"))
        self.assertEqual(self.call("GET", "/api/get-params?paramType=opex_vivienda")[1]["total"], 0)  # el piloto no se toca
        st, audit = self.call("GET", "/api/get-audit" + q)
        self.assertEqual([a["resultado"] for a in audit["items"]], ["EXITOSO", "RECHAZADO"])
        self.assertEqual(self.call("POST", "/sandbox/reset")[0], 200)
        self.assertEqual(self.call("GET", "/api/get-params" + q)[1]["total"], 0)

    def test_sin_edicion_ni_borrado(self):
        for method in ("PUT", "DELETE", "PATCH"):
            req = urllib.request.Request(self.base + "/api/get-params?paramType=rp_actual_vivienda", method=method)
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                urllib.request.urlopen(req)
            self.assertIn(ctx.exception.code, (404, 501))


if __name__ == "__main__":
    unittest.main()
