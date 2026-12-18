"""HU TO_100 Estamentos: crear, editar, duplicado, eliminacion bloqueada, auditoria, grilla y HTTP real."""
import json
import threading
import unittest
import urllib.error
import urllib.request

import admin_support as a
import config
import local_runner

DUP = "el registro que se intenta crear ya se encuentra incluido dentro del parámetro"
EN_USO = "No se puede eliminar: el estamento está en uso"


class EstamentosTest(unittest.TestCase):
    def setUp(self):
        self.api = a.Api("estamentos", a.make_repo("estamentos", seed=False))

    def test_crear_id_automatico_consecutivo_y_no_editable(self):
        st, r1 = self.api.create(descripcion="Empleado")
        st2, r2 = self.api.create(descripcion="Pensionado", id=99)  # el ID del cuerpo se ignora
        self.assertEqual((st, st2, r1["id"], r2["id"]), (201, 201, 1, 2))
        self.assertEqual(r1["usuario_actualizacion"], "ana.ficticia")

    def test_editar_cambia_descripcion_pero_no_el_id(self):
        _, r = self.api.create(descripcion="Empleado")
        st, out = self.api.update(r["id"], descripcion="Empleado publico", id=50)
        self.assertEqual((st, out["id"], out["descripcion"]), (200, 1, "Empleado publico"))
        self.assertEqual(self.api.repo.get_by_id(1).descripcion, "Empleado publico")
        self.assertIsNone(self.api.repo.get_by_id(50))

    def test_editar_inexistente_es_404(self):
        self.assertEqual(self.api.update(7, descripcion="X")[0], 404)

    def test_descripcion_obligatoria_y_maximo_100(self):
        for body in ({}, {"descripcion": ""}, {"descripcion": "   "}, {"descripcion": None}, {"descripcion": 5}):
            st, out = self.api.create(**body)
            self.assertEqual((st, out["codigo"]), (400, "DESCRIPCION_VACIA"), body)
        self.assertEqual(self.api.create(descripcion="x" * 100)[0], 201)
        st, out = self.api.create(descripcion="y" * 101)
        self.assertEqual((st, out["codigo"]), (400, "DESCRIPCION_LARGA"))

    def test_duplicado_sin_distinguir_mayusculas_ni_espacios(self):
        self.api.create(descripcion="Empleado Publico")
        for d in ("EMPLEADO PUBLICO", "  empleado   publico ", "EmpleadoPublico"):
            st, out = self.api.create(descripcion=d)
            self.assertEqual((st, out["codigo"], out["error"]), (409, "DUPLICADO", DUP), d)
        self.assertEqual(self.api.grid()[1]["total"], 1)

    def test_bandera_duplicado_solo_recorta_extremos(self):
        # la llave se guarda al crear (la calcula el caso de uso): la bandera debe regir desde el primer alta
        old = config.FLAGS["DUP_IGNORE_ALL_SPACES"]
        config.FLAGS["DUP_IGNORE_ALL_SPACES"] = False
        try:
            self.api.create(descripcion="Empleado Publico")
            self.assertEqual(self.api.create(descripcion="EmpleadoPublico")[0], 201)
            self.assertEqual(self.api.create(descripcion="  EMPLEADO   PUBLICO ")[0], 409)
        finally:
            config.FLAGS["DUP_IGNORE_ALL_SPACES"] = old

    def test_editar_con_la_descripcion_de_otro_es_duplicado_pero_con_la_propia_no(self):
        self.api.create(descripcion="A")
        self.api.create(descripcion="B")
        self.assertEqual(self.api.update(2, descripcion="a")[0], 409)
        self.assertEqual(self.api.update(2, descripcion="b ")[0], 200)  # su propia descripcion (cambio de formato)

    def test_eliminar_libre_y_no_reutiliza_id(self):
        self.api.create(descripcion="A")
        st, out = self.api.delete(1)
        self.assertEqual((st, out["eliminado"]), (200, True))
        self.assertEqual(self.api.grid()[1]["total"], 0)
        self.assertEqual(self.api.create(descripcion="B")[1]["id"], 2)
        self.assertEqual(self.api.delete(1)[0], 404)

    def test_eliminacion_bloqueada_por_cada_tabla_de_uso(self):
        for table in ("TBL_APROB_ESTABLECIMIENTO", "TBL_APROB_ESTAMENTO_ESPECIALES"):
            api = a.Api("estamentos", a.make_repo("estamentos", seed=False))
            api.create(descripcion="Usado")
            api.repo.usage[table].add(1)
            st, out = api.delete(1)
            self.assertEqual((st, out["codigo"], out["error"]), (409, "EN_USO", EN_USO), table)
            self.assertIsNotNone(api.repo.get_by_id(1))
            self.assertEqual([x["operacion"] for x in api.audit()[1]["items"]], ["CREAR"])  # el rechazo no audita

    def test_bandera_apaga_el_bloqueo(self):
        self.api.create(descripcion="Usado")
        self.api.repo.usage["TBL_APROB_ESTABLECIMIENTO"].add(1)
        old = config.FLAGS["ESTAMENTO_BLOCK_DELETE_IF_IN_USE"]
        config.FLAGS["ESTAMENTO_BLOCK_DELETE_IF_IN_USE"] = False
        try:
            self.assertEqual(self.api.delete(1)[0], 200)
        finally:
            config.FLAGS["ESTAMENTO_BLOCK_DELETE_IF_IN_USE"] = old

    def test_se_puede_editar_un_estamento_en_uso(self):
        self.api.create(descripcion="Usado")
        self.api.repo.usage["TBL_APROB_ESTABLECIMIENTO"].add(1)
        self.assertEqual(self.api.update(1, descripcion="Usado renombrado")[0], 200)

    def test_auditoria_usuario_operacion_valor_anterior_y_nuevo(self):
        self.api.create(descripcion="A")
        self.api.user = "beto.ficticio"
        self.api.update(1, descripcion="B")
        self.api.delete(1)
        self.api.create(descripcion="B")
        self.api.create(descripcion="b")  # rechazado: no audita
        items = self.api.audit()[1]["items"]
        self.assertEqual([i["operacion"] for i in items], ["CREAR", "ELIMINAR", "EDITAR", "CREAR"])  # mas reciente primero
        edit = items[2]
        self.assertEqual((edit["usuario"], json.loads(edit["valor_anterior"])["descripcion"], json.loads(edit["valor_nuevo"])["descripcion"]),
                         ("beto.ficticio", "A", "B"))
        self.assertTrue(edit["fecha_hora"].endswith("Z"))
        self.assertIsNone(items[1]["valor_nuevo"])

    def test_grilla_10_por_pagina_orden_por_id_y_busqueda(self):
        api = a.Api("estamentos")  # con datos ficticios de arranque (12)
        st, p1 = api.grid()
        self.assertEqual((st, len(p1["items"]), p1["total"], p1["total_pages"]), (200, 10, 12, 2))
        self.assertEqual([i["id"] for i in p1["items"]], list(range(1, 11)))
        self.assertEqual([i["id"] for i in api.grid(page=2)[1]["items"]], [11, 12])
        self.assertEqual(api.grid(descripcion="ficticio b")[1]["total"], 1)   # contiene, sin distinguir mayusculas
        self.assertEqual(api.grid(descripcion="inexistente")[1]["total"], 0)
        self.assertEqual(api.grid(page=0)[0], 400)

    def test_busqueda_sensible_a_mayusculas_por_bandera(self):
        api = a.Api("estamentos")
        config.FLAGS["SEARCH_CASE_SENSITIVE"] = True
        try:
            self.assertEqual(api.grid(descripcion="ficticio b")[1]["total"], 0)
            self.assertEqual(api.grid(descripcion="FICTICIO B")[1]["total"], 1)
        finally:
            config.FLAGS["SEARCH_CASE_SENSITIVE"] = False

    def test_datos_de_arranque_tienen_estamentos_en_uso(self):
        api = a.Api("estamentos")
        self.assertEqual(api.delete(1)[1]["error"], EN_USO)
        self.assertEqual(api.delete(3)[1]["error"], EN_USO)   # usado solo en la tabla de especiales
        self.assertEqual(api.delete(4)[0], 200)

    def test_tabla_y_metodo_no_soportados(self):
        self.assertEqual(self.api.call("GET", "get-table", None, table="otra")[0], 400)
        self.assertEqual(self.api.call("PATCH", "save-record")[0], 405)
        self.assertEqual(self.api.call("POST", "save-record", None)[0], 400)
        self.assertEqual(self.api.delete("abc")[0], 400)

    def test_catalogo_lista_todos_los_estamentos(self):
        self.api.create(descripcion="A")
        self.api.create(descripcion="B")
        self.assertEqual(self.api.call("GET", "get-catalog")[1]["items"], [{"id": 1, "descripcion": "A"}, {"id": 2, "descripcion": "B"}])


class EstamentosHttpTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = local_runner.serve(port=0, admin_repos={"estamentos": a.make_repo("estamentos")})
        cls.base = "http://127.0.0.1:%d" % cls.srv.server_address[1]
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.srv.server_close()

    def call(self, method, path, body=None):
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(self.base + path, data=data, method=method,
                                     headers={"Content-Type": "application/json", "X-Usuario": "ana.http"})
        try:
            with urllib.request.urlopen(req) as resp:
                return resp.status, json.loads(resp.read())
        except urllib.error.HTTPError as exc:
            return exc.code, json.loads(exc.read())

    def test_flujo_crud_por_http(self):
        t = "?table=estamentos"
        st, new = self.call("POST", "/api/admin/save-record" + t, {"descripcion": "Nuevo estamento"})
        self.assertEqual((st, new["id"]), (201, 13))
        self.assertEqual(self.call("POST", "/api/admin/save-record" + t, {"descripcion": "NUEVO ESTAMENTO"})[0], 409)
        st, out = self.call("PUT", "/api/admin/save-record%s&id=13" % t, {"descripcion": "Nuevo estamento 2"})
        self.assertEqual((st, out["descripcion"], out["usuario_actualizacion"]), (200, "Nuevo estamento 2", "ana.http"))
        st, out = self.call("DELETE", "/api/admin/delete-record%s&id=1" % t)
        self.assertEqual((st, out["error"]), (409, EN_USO))
        self.assertEqual(self.call("DELETE", "/api/admin/delete-record%s&id=13" % t)[0], 200)
        st, grid = self.call("GET", "/api/admin/get-table%s&page=2" % t)
        self.assertEqual((st, grid["total"], len(grid["items"])), (200, 12, 2))
        self.assertEqual(self.call("GET", "/api/admin/get-audit" + t)[1]["items"][0]["operacion"], "ELIMINAR")


if __name__ == "__main__":
    unittest.main()
