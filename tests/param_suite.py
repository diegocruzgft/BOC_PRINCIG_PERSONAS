"""Suite comun de los parametros de cargue Excel de la Ola 2 (VIV_022, 016, 015, 019, 021, 014). Cada HU la hereda y declara
sus datos (tipo, total, mensaje de duplicado, orden, filtros). Cubre lo que pide la peticion: cargue valido, duplicado,
columna faltante, columna extra, valor fuera de rango; mas columna duplicada, reemplazo total, cargue fallido sin efecto,
paginacion, orden, filtros, catalogos contra el repositorio y ausencia de endpoints de edicion (si la HU es solo Excel).
Alineada al SP real (SP_MERGE_VIV_FACTOR_AJUSTE_FTP): el caso de uso solo valida la estructura del Excel; los tipos, rangos, catalogos y
duplicados los valida el SP (su doble en memoria) y devuelve UN mensaje (el del primer paso que falla), sin numero de fila. El mensaje de
duplicado es el de cada HU (S0 v2 en los SP nuevos; el de su SP real en VIV_014, VIV_015 y VIV_016)."""
import json
import threading
import unittest
import urllib.error
import urllib.request

import support as s
import config
import local_runner
from api import home_loan_params_controller as handlers
from application.use_cases.load_home_loan_params_use_case import iso
from dependencies import REPOSITORIES
from api.home_loan_params_controller import LOAD_USE_CASES, UPDATE_USE_CASES

IN_MEMORY = {sql_repo.PARAM_TYPE: memory_repo for sql_repo, memory_repo in REPOSITORIES}


class ParamSuite:
    PT = None            # paramType
    TOTAL = 36           # filas del Excel valido
    DUP_MSG = None       # mensaje exacto esperado para la primera fila del Excel de duplicados
    FIRST = None         # primera fila (llave completa) del orden esperado, como tupla de la grilla
    ORDER = None         # funcion item de la grilla -> clave de orden esperada (escrita a mano en cada HU)
    BASE = None          # registro valido (dict por campo) para armar casos a mano
    FILTERS = ()         # (consulta, total esperado)
    READ_ONLY = True     # sin edicion manual
    KEYF = "segmento"    # campo de catalogo de la llave que usan las pruebas comunes
    KEYCAT = "segmentos" # su catalogo en el repositorio
    ALTS = ("SEG_FICTICIO_B", "SEG_FICTICIO_C")  # dos valores validos distintos del base para ese campo
    EXTRA_REPO = {}      # argumentos extra del repositorio para el caso «catalogo del repositorio»

    # ---- utilidades
    @property
    def uc(self):
        return LOAD_USE_CASES[self.PT]

    @property
    def headers(self):
        return config.valid_columns(self.PT, [c.header for c in self.uc.COLUMNS])

    @property
    def filter_attrs(self):
        return [c.attr for c in self.uc.COLUMNS if c.filter]

    def newrepo(self, **kw):
        return IN_MEMORY[self.PT](**kw)

    def rowof(self, **over):
        rec = dict(self.BASE, **over)
        return [rec[c.attr] for c in self.uc.COLUMNS]

    def xl(self, rows, header=None):
        return s.build_xlsx([header or self.headers] + rows)

    def load(self, repo, data, **kw):
        return s.load(repo, data, param_type=self.PT, **kw)

    def sp_message(self, rows, repo=None, **kw):
        """Carga un Excel con `rows` y exige UN rechazo del SP (VALIDACION_SP, sin fila); devuelve el mensaje del SP."""
        r = self.load(repo or self.newrepo(), self.xl(rows), **kw)
        self.assertEqual(s.codes(r), ["VALIDACION_SP"], r.errors)
        self.assertIsNone(r.errors[0]["fila"])
        return r.errors[0]["mensaje"]

    def required_msg(self):
        """Paso 4 del SP: nombra los campos a validar (texto armado por el SP con las etiquetas de la HU)."""
        from infrastructure.repositories.sp_spec import required_message
        return required_message(next(r for r, _ in REPOSITORIES if r.PARAM_TYPE == self.PT).SP_SPEC)

    def snap(self, repo):
        return s.snapshot_dicts(repo)

    def fx(self, kind):
        return s.fixture("%s_%s.xlsx" % (self.PT, kind))

    def get(self, repo, **q):
        q.setdefault("paramType", self.PT)
        return handlers.get_params({self.PT: repo}, {k: str(v) for k, v in q.items()})

    # ---- Excel ficticios del generador
    def test_fixture_valido(self):
        repo = self.newrepo()
        r = self.load(repo, self.fx("valido"), user="ana.ficticia")
        self.assertTrue(r.ok, r.errors)
        self.assertEqual((r.loaded, r.replaced), (self.TOTAL, 0))
        self.assertEqual(repo.get_last_load().usuario, "ana.ficticia")  # CA: ultimo cargue con usuario, fecha y hora
        self.assertRegex(iso(repo.get_last_load().fecha_hora), r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")

    def test_fixture_duplicado_mensaje_exacto(self):
        repo = self.newrepo()
        r = self.load(repo, self.fx("duplicados"))
        self.assertEqual(s.codes(r), ["LLAVE_DUPLICADA"])
        self.assertEqual(r.errors[0]["mensaje"], self.DUP_MSG)
        self.assertIsNone(r.errors[0]["fila"])  # el SP no devuelve numero de fila
        self.assertEqual(self.snap(repo), [])  # no se cargo nada

    def test_fixture_columna_faltante(self):
        r = self.load(self.newrepo(), self.fx("columna_faltante"))
        self.assertEqual(s.codes(r), ["COLUMNA_FALTANTE"])
        self.assertIn(self.headers[-1], r.errors[0]["mensaje"])

    def test_fixture_columna_adicional_se_ignora(self):
        repo = self.newrepo()
        r = self.load(repo, self.fx("columna_adicional"))
        self.assertTrue(r.ok, r.errors)
        self.assertEqual(r.loaded, 5)
        self.assertNotIn("comentario", self.snap(repo)[0])

    def test_fixture_fuera_de_rango(self):
        """El Excel trae 3 filas con valores invalidos (un texto, un negativo, un 5 sin %); el SP devuelve UN mensaje: el del primer paso
        que falla (paso 4: obligatorios y tipos, por el texto 'abc'). Los rangos de cada HU se prueban uno a uno en su prueba propia."""
        repo = self.newrepo()
        r = self.load(repo, self.fx("fuera_de_rango"))
        self.assertEqual(s.codes(r), ["VALIDACION_SP"])
        self.assertTrue(r.errors[0]["mensaje"].startswith("Verifique los campos obligatorios y sus tipos: "), r.errors)
        self.assertIsNone(r.errors[0]["fila"])
        self.assertEqual(self.snap(repo), [])

    def test_fixture_columna_duplicada(self):
        r = self.load(self.newrepo(), self.fx("columna_duplicada"))
        self.assertEqual(s.codes(r), ["COLUMNA_DUPLICADA"])

    # ---- reglas comunes
    def test_reemplazo_total_y_cargue_fallido_no_cambia_nada(self):
        repo = self.newrepo()
        k = self.KEYF
        self.load(repo, self.xl([self.rowof(), self.rowof(**{k: self.ALTS[0]})]))
        r = self.load(repo, self.xl([self.rowof(**{k: self.ALTS[1]})]), user="beto.ficticio")
        self.assertTrue(r.ok, r.errors)
        self.assertEqual(r.replaced, 2)
        self.assertEqual([x[k] for x in self.snap(repo)], [self.ALTS[1]])
        before, last = self.snap(repo), repo.get_last_load()
        for bad in (self.xl([self.rowof(), self.rowof()]), b"no es un excel"):
            self.assertFalse(self.load(repo, bad, user="otro").ok)
        self.assertEqual(self.snap(repo), before)
        self.assertEqual(repo.get_last_load(), last)
        self.assertEqual(repo.get_audit(1, 10)[0][0].resultado, "RECHAZADO")
        repo.fail_on_replace = True
        self.assertEqual(s.codes(self.load(repo, self.xl([self.rowof()]))), ["ERROR_REPOSITORIO"])
        self.assertEqual(self.snap(repo), before)

    def test_duplicado_ignora_mayusculas_del_catalogo(self):
        r = self.load(self.newrepo(), self.xl([self.rowof(), self.rowof(**{self.KEYF: self.BASE[self.KEYF].lower()})]))
        self.assertEqual(s.codes(r), ["LLAVE_DUPLICADA"])

    def test_campo_obligatorio_vacio_y_catalogos_contra_el_repositorio(self):
        k = self.KEYF
        r = self.load(self.newrepo(), self.xl([self.rowof(**{k: None})]))
        self.assertEqual(s.codes(r), ["VALIDACION_SP"])  # paso 4 del SP: campo obligatorio vacio
        self.assertTrue(r.errors[0]["mensaje"].startswith("Verifique los campos obligatorios y sus tipos: "))
        r = self.load(self.newrepo(), self.xl([self.rowof(**{k: "NO_EXISTE"})]))
        self.assertEqual(s.codes(r), ["VALIDACION_SP"])  # pasos 7 y 8 del SP: lista de no encontrados
        self.assertRegex(r.errors[0]["mensaje"], r"^(Los|Las) siguientes .* no se encuentran parametrizad[oa]s: NO_EXISTE$")
        # el catalogo viene del repositorio, no de listas fijas: con otro catalogo el mismo archivo es valido
        repo = self.newrepo(**dict(self.EXTRA_REPO, **{self.KEYCAT: ["NO_EXISTE"]}))
        self.assertTrue(self.load(repo, self.xl([self.rowof(**{k: "NO_EXISTE"})])).ok)

    def test_archivo_vacio_o_sin_registros(self):
        self.assertEqual(s.codes(self.load(self.newrepo(), self.xl([]))), ["ESTRUCTURA_INVALIDA"])
        self.assertEqual(s.codes(self.load(self.newrepo(), b"")), ["ESTRUCTURA_INVALIDA"])

    # ---- grilla: 10 por pagina, orden y filtros
    def test_paginacion_orden_y_ultimo_cargue(self):
        repo = self.newrepo()
        self.assertTrue(self.load(repo, self.fx("valido"), user="ana.ficticia").ok)
        st, p1 = self.get(repo, page=1)
        pages = -(-self.TOTAL // 10)
        self.assertEqual((st, len(p1["items"]), p1["total"], p1["total_pages"], p1["page_size"]), (200, 10, self.TOTAL, pages, 10))
        self.assertEqual(len(self.get(repo, page=pages)[1]["items"]), self.TOTAL - 10 * (pages - 1))
        self.assertEqual(self.get(repo, page=pages + 1)[1]["items"], [])
        items = [i for p in range(1, pages + 1) for i in self.get(repo, page=p)[1]["items"]]
        keys = [self.ORDER(i) for i in items]
        self.assertEqual(keys, sorted(keys))
        self.assertEqual(self.get(repo)[1]["ultimo_cargue"]["usuario"], "ana.ficticia")
        self.assertEqual(self.FIRST, tuple(items[0][f] for f in self.uc.key_attrs()))

    def test_filtros(self):
        repo = self.newrepo()
        self.assertTrue(self.load(repo, self.fx("valido")).ok)
        for query, total in self.FILTERS:
            self.assertEqual(self.get(repo, **query)[1]["total"], total, query)
        self.assertEqual(self.get(repo, **{self.filter_attrs[0]: "inexistente"})[1]["total"], 0)

    def test_filtro_invalido_o_pagina_invalida_es_400(self):
        repo = self.newrepo()
        self.assertEqual(self.get(repo, page=0)[0], 400)
        self.assertEqual(self.get(repo, page="x")[0], 400)
        self.assertEqual(handlers.get_params({self.PT: repo}, {"paramType": "no_existe"})[0], 400)

    def test_auditoria_por_cargue(self):
        repo = self.newrepo()
        self.load(repo, self.xl([self.rowof()]), user="u1")
        self.load(repo, self.xl([self.rowof(), self.rowof()]), user="u2")
        st, a = handlers.get_audit({self.PT: repo}, {"paramType": self.PT})
        self.assertEqual((st, [x["usuario"] for x in a["items"]], a["items"][0]["resultado"]), (200, ["u2", "u1"], "RECHAZADO"))


class HttpSuite:
    """Flujo por HTTP real contra el runner local (mismos 3 endpoints del backend)."""
    @classmethod
    def setUpClass(cls):
        cls.srv = local_runner.serve({cls.PT: IN_MEMORY[cls.PT]()}, port=0)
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

    def test_flujo_http(self):
        q = "?paramType=" + self.PT
        self.call("POST", "/sandbox/reset")  # el servidor se comparte entre pruebas de la clase
        body, h = self.multipart("dup.xlsx", self.fx("duplicados"))
        st, out = self.call("POST", "/api/load-params" + q, body, h)
        self.assertEqual(st, 422)
        self.assertEqual(out["errores"][0]["mensaje"], self.DUP_MSG)
        self.assertEqual(self.call("GET", "/api/get-params" + q)[1]["total"], 0)
        body, h = self.multipart("ok.xlsx", self.fx("valido"))
        st, out = self.call("POST", "/api/load-params" + q, body, h)
        self.assertEqual((st, out["registros_cargados"]), (200, self.TOTAL))
        st, grid = self.call("GET", "/api/get-params" + q + "&page=2")
        self.assertEqual((st, grid["total"], len(grid["items"]), grid["ultimo_cargue"]["usuario"]), (200, self.TOTAL, min(10, self.TOTAL - 10), "ana.http"))
        st, audit = self.call("GET", "/api/get-audit" + q)
        self.assertEqual([a["resultado"] for a in audit["items"]], ["EXITOSO", "RECHAZADO"])

    def test_meta_del_sandbox(self):
        st, meta = self.call("GET", "/sandbox/meta")
        mine = next(m for m in meta if m["paramType"] == self.PT)
        self.assertEqual((st, [c["campo"] for c in mine["columnas"]], mine["editable"]),
                         (200, [c.attr for c in self.uc.COLUMNS], list(UPDATE_USE_CASES[self.PT].EDITABLE) if self.PT in UPDATE_USE_CASES else []))

    def test_sin_endpoints_de_edicion_ni_borrado(self):
        if not self.READ_ONLY:
            self.skipTest("esta HU permite edicion manual: ver sus pruebas propias")
        for method in ("PUT", "DELETE", "PATCH"):
            req = urllib.request.Request(self.base + "/api/get-params?paramType=" + self.PT, method=method)
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                urllib.request.urlopen(req)
            self.assertIn(ctx.exception.code, (404, 405, 501))
        # y la edicion manual tampoco existe para estos parametros: 405 con mensaje, sin tocar datos
        st, out = self.call("PUT", "/api/update-param?paramType=" + self.PT, json.dumps({"clave": {}, "cambios": {"x": 1}}).encode(),
                            {"Content-Type": "application/json"})
        self.assertEqual(st, 405)
