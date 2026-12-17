"""HU TO_117 Descarga del historico de parametros de valor unico. Supuestos S117-1..5 (ver docs/ola4)."""
import os
import threading
import unittest
import urllib.error
import urllib.request
import json
from datetime import datetime, timezone
from unittest import mock

import support_ola4 as s
from mpp_ola4 import config
from mpp_ola4.adapters.in_memory import InMemoryOla4Repository
from mpp_ola4.handlers import download_history
from mpp_ola4.history import DownloadHistoryUseCase, Forbidden, add_months, validate_range
from mpp_ola4.query_use_cases import InvalidRequest
import local_runner_ola4

ROL = "Administrador Pricing Personas"
LI, VIV = config.PRODUCT_LI, config.PRODUCT_VIV


def utc(y, m, d, hh=0, mm=0, ss=0):
    return datetime(y, m, d, hh, mm, ss, tzinfo=timezone.utc)


def q(pt="pi_max_value", ini="2026-01-01", fin="2026-12-31"):
    return {"paramType": pt, "fechaInicio": ini, "fechaFin": fin}


class UseCaseTest(unittest.TestCase):
    def setUp(self):
        self.repo = InMemoryOla4Repository()
        r = self.repo
        r.add_value("pi_max_value", LI, "ana", 1.5, utc(2026, 3, 10, 15, 0, 0))
        r.add_value("pi_max_value", VIV, "beto", 2.25, utc(2026, 5, 1, 9, 30, 0))
        r.add_value("pi_max_value", LI, "cata", 3, utc(2026, 4, 1, 12, 0, 0))
        r.add_value("usury_rate", LI, "ana", 20.5, utc(2026, 3, 10, 15, 0, 0))

    def run_uc(self, query, role=ROL):
        return DownloadHistoryUseCase(self.repo).execute(query, role)

    def test_criterio1_columnas_y_orden_descendente_con_producto(self):
        out = self.run_uc(q())
        rows = s.read_xlsx(out["content"])
        self.assertEqual(rows[0], ["Producto", "Usuario que hizo el cargue", "Fecha de cargue", "Valor cargado"])
        self.assertEqual([r[1] for r in rows[1:]], ["beto", "cata", "ana"])  # mas reciente primero
        self.assertEqual(rows[1], [VIV, "beto", "2026-05-01 04:30:00", 2.25])  # S117-2: 09:30 UTC = 04:30 Colombia
        self.assertEqual(out["registros"], 3)
        self.assertEqual(out["filename"], "historico_pi_max_value_2026-01-01_2026-12-31.xlsx")

    def test_solo_el_parametro_pedido(self):
        rows = s.read_xlsx(self.run_uc(q("usury_rate"))["content"])
        self.assertEqual([r[1] for r in rows[1:]], ["ana"])

    def test_los_5_parametros_aceptados_y_otro_rechazado(self):
        self.assertEqual(sorted(config.HISTORY_PARAMS), sorted(["penalty_cred_acc", "usury_rate", "currentDeposists_percentageAv", "pi_max_value", "min_rate_padlock"]))
        for pt in config.HISTORY_PARAMS:
            self.assertIn("sin_datos" if pt not in ("pi_max_value", "usury_rate") else "content", self.run_uc(q(pt)))
        for bad in ("opex", None, ""):
            with self.assertRaises(InvalidRequest):
                self.run_uc(q(bad))

    def test_s117_2_rango_inclusivo_en_hora_de_colombia(self):
        repo = InMemoryOla4Repository()
        repo.add_value("usury_rate", LI, "a", 1, utc(2026, 3, 2, 4, 59, 59))   # 01-mar 23:59:59 Colombia
        repo.add_value("usury_rate", LI, "b", 2, utc(2026, 3, 2, 5, 0, 0))     # 02-mar 00:00:00 Colombia
        repo.add_value("usury_rate", LI, "c", 3, utc(2026, 3, 3, 4, 59, 59))   # 02-mar 23:59:59 Colombia
        repo.add_value("usury_rate", LI, "d", 4, utc(2026, 3, 3, 5, 0, 0))     # 03-mar 00:00:00 Colombia
        users = lambda ini, fin: [r[1] for r in s.read_xlsx(DownloadHistoryUseCase(repo).execute(q("usury_rate", ini, fin), ROL)["content"])[1:]]
        self.assertEqual(users("2026-03-02", "2026-03-02"), ["c", "b"])           # un solo dia, ambos extremos
        self.assertEqual(users("2026-03-01", "2026-03-02"), ["c", "b", "a"])
        self.assertEqual(users("2026-03-02", "2026-03-03"), ["d", "c", "b"])

    def test_incluye_el_dia_actual(self):
        repo = InMemoryOla4Repository()
        hoy = datetime.now(timezone.utc)
        repo.add_value("usury_rate", LI, "hoy", 5, hoy)
        from datetime import timedelta
        local = (hoy + timedelta(hours=-5)).date().isoformat()
        out = DownloadHistoryUseCase(repo).execute(q("usury_rate", local, local), ROL)
        self.assertEqual(out["registros"], 1)

    def test_s117_4_sin_datos_no_genera_archivo(self):
        out = self.run_uc(q(ini="2025-01-01", fin="2025-01-31"))
        self.assertEqual(out, {"sin_datos": True, "mensaje": "Sin información para el rango seleccionado"})

    def test_criterio2_fechas_obligatorias_y_formato(self):
        for ini, fin in ((None, "2026-01-01"), ("2026-01-01", None), ("", ""), ("2026-13-01", "2026-12-01"), ("01/01/2026", "2026-12-01")):
            with self.assertRaises(InvalidRequest):
                self.run_uc(q(ini=ini, fin=fin))

    def test_criterio2_fin_menor_que_inicio_es_error_y_igual_es_valido(self):
        with self.assertRaises(InvalidRequest) as ctx:
            self.run_uc(q(ini="2026-05-02", fin="2026-05-01"))
        self.assertIn("mayor o igual", str(ctx.exception))
        self.assertIn("sin_datos", self.run_uc(q(ini="2026-05-02", fin="2026-05-02")))

    def test_s117_5_maximo_12_meses_y_bandera(self):
        self.assertIn("content", self.run_uc(q(ini="2026-01-01", fin="2026-12-31")))        # justo 12 meses
        with self.assertRaises(InvalidRequest) as ctx:
            self.run_uc(q(ini="2026-01-01", fin="2027-01-01"))                               # 12 meses + 1 dia
        self.assertIn("12 meses", str(ctx.exception))
        with mock.patch.dict(os.environ, {"OLA4_S117_MAX_RANGE_MONTHS": "0"}):
            self.assertIn("sin_datos", self.run_uc(q(ini="2020-01-01", fin="2026-02-01")))
        with mock.patch.dict(os.environ, {"OLA4_S117_MAX_RANGE_MONTHS": "1"}):
            with self.assertRaises(InvalidRequest):
                self.run_uc(q(ini="2026-01-01", fin="2026-02-01"))

    def test_add_months_fin_de_mes(self):
        from datetime import date
        self.assertEqual(add_months(date(2026, 1, 31), 1), date(2026, 2, 28))
        self.assertEqual(add_months(date(2026, 11, 15), 3), date(2027, 2, 15))
        validate_range(date(2024, 2, 29), date(2025, 2, 27))  # no lanza

    def test_s117_3_solo_administrador_pricing_personas(self):
        for role in (None, "", "Analista", "administrador pricing personas"):
            with self.assertRaises(Forbidden):
                self.run_uc(q(), role=role)
        with mock.patch.dict(os.environ, {"OLA4_S117_ENFORCE_ROLE": "0"}):
            self.assertIn("content", self.run_uc(q(), role=None))
        with mock.patch.dict(os.environ, {"OLA4_S117_ALLOWED_ROLE": "Otro Rol"}):
            self.assertIn("content", self.run_uc(q(), role="Otro Rol"))

    def test_la_zona_horaria_es_configurable(self):
        with mock.patch.dict(os.environ, {"OLA4_S117_TZ_OFFSET_HOURS": "0"}):
            rows = s.read_xlsx(self.run_uc(q())["content"])
        self.assertEqual(rows[1][2], "2026-05-01 09:30:00")

    def test_valores_decimales_se_escriben_como_numero(self):
        from decimal import Decimal
        self.repo.add_value("usury_rate", LI, "dec", Decimal("12.3400"), utc(2026, 6, 1, 12))
        rows = s.read_xlsx(self.run_uc(q("usury_rate"))["content"])
        self.assertEqual(rows[1][3], 12.34)


class SeedTest(unittest.TestCase):
    def test_sandbox_trae_historico_ficticio_y_reset_lo_restaura(self):
        repo = InMemoryOla4Repository(seed_history=True)
        out = DownloadHistoryUseCase(repo).execute(q("pi_max_value", "2026-01-01", "2026-12-31"), ROL)
        self.assertEqual(out["registros"], 14)  # 2 productos x 7 cargues
        self.assertEqual(DownloadHistoryUseCase(repo).execute(q("usury_rate", "2026-01-01", "2026-12-31"), ROL)["registros"], 7)
        repo.add_value("usury_rate", LI, "x", 1, utc(2026, 7, 1))
        repo.reset()
        self.assertEqual(DownloadHistoryUseCase(repo).execute(q("usury_rate", "2026-01-01", "2026-12-31"), ROL)["registros"], 7)

    def test_datos_ficticios_cerca_de_medianoche_utc(self):
        repo = InMemoryOla4Repository(seed_history=True)
        rows = s.read_xlsx(DownloadHistoryUseCase(repo).execute(q("usury_rate", "2026-03-01", "2026-03-01"), ROL)["content"])
        self.assertEqual(len(rows) - 1, 1)  # el cargue del 02-mar 03:30 UTC cae el 01-mar en Colombia
        self.assertEqual(rows[1][2], "2026-03-01 22:30:00")


class HandlerAndHttpTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.repo = InMemoryOla4Repository(seed_history=True)
        cls.srv = local_runner_ola4.serve(cls.repo, port=0)
        cls.base = "http://127.0.0.1:%d" % cls.srv.server_address[1]
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.srv.server_close()

    def get(self, qs, rol=ROL):
        req = urllib.request.Request(self.base + "/api/download-history?" + qs, headers={"X-Rol": rol} if rol else {})
        try:
            with urllib.request.urlopen(req) as resp:
                return resp.status, resp.headers, resp.read()
        except urllib.error.HTTPError as exc:
            return exc.code, exc.headers, exc.read()

    def test_descarga_http_excel(self):
        st, h, body = self.get("paramType=pi_max_value&fechaInicio=2026-01-01&fechaFin=2026-12-31")
        self.assertEqual(st, 200)
        self.assertIn("spreadsheetml", h["Content-Type"])
        self.assertIn("historico_pi_max_value_2026-01-01_2026-12-31.xlsx", h["Content-Disposition"])
        self.assertEqual(len(s.read_xlsx(body)), 15)

    def test_http_errores_y_sin_datos(self):
        st, h, body = self.get("paramType=pi_max_value&fechaInicio=2026-01-01&fechaFin=2026-12-31", rol=None)
        self.assertEqual(st, 403)
        st, h, body = self.get("paramType=pi_max_value&fechaInicio=2026-05-02&fechaFin=2026-05-01")
        self.assertEqual(st, 400)
        self.assertIn("mayor o igual", json.loads(body)["error"])
        st, h, body = self.get("paramType=pi_max_value&fechaInicio=2026-01-01")
        self.assertEqual(st, 400)
        st, h, body = self.get("paramType=pi_max_value&fechaInicio=2020-01-01&fechaFin=2020-01-31")
        self.assertEqual((st, json.loads(body)["mensaje"]), (200, "Sin información para el rango seleccionado"))
        self.assertIn("json", h["Content-Type"])

    def test_handler_directo(self):
        st, out = download_history(InMemoryOla4Repository(), q(), {"x-rol": ROL})
        self.assertEqual((st, out["sin_datos"]), (200, True))


if __name__ == "__main__":
    unittest.main()
