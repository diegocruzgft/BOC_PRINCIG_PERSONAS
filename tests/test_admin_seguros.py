"""HU VIV_023 Seguros Vivienda: crear, editar, duplicado, inactivacion (sin borrado fisico), catalogo para VIV_024 y HTTP real."""
import json
import threading
import unittest
import urllib.error
import urllib.request

import admin_support as a
from mpp_admin import config
import local_runner


class SegurosTest(unittest.TestCase):
    def setUp(self):
        self.api = a.Api("seguros_vivienda", a.make_repo("seguros_vivienda", seed=False))

    def test_crear_id_automatico_con_usuario_fecha_y_estado(self):
        st, r1 = self.api.create(descripcion="Seguro de vida", estado="Activo", id=77)
        st2, r2 = self.api.create(descripcion="Seguro de incendio", estado="Inactivo")
        self.assertEqual((st, st2, r1["id"], r2["id"], r2["estado"]), (201, 201, 1, 2, "Inactivo"))
        self.assertEqual(r1["usuario_actualizacion"], "ana.ficticia")
        self.assertRegex(r1["fecha_actualizacion"], r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")

    def test_estado_normaliza_y_es_obligatorio(self):
        self.assertEqual(self.api.create(descripcion="A", estado="activo")[1]["estado"], "Activo")
        for body in ({"descripcion": "B"}, {"descripcion": "B", "estado": ""}, {"descripcion": "B", "estado": "Otro"}):
            st, out = self.api.create(**body)
            self.assertEqual((st, out["codigo"]), (400, "ESTADO_INVALIDO"), body)

    def test_descripcion_obligatoria_y_maximo_60(self):
        self.assertEqual(self.api.create(descripcion=" ", estado="Activo")[1]["codigo"], "DESCRIPCION_VACIA")
        self.assertEqual(self.api.create(descripcion="x" * 60, estado="Activo")[0], 201)
        st, out = self.api.create(descripcion="x" * 61, estado="Activo")
        self.assertEqual((st, out["codigo"]), (400, "DESCRIPCION_LARGA"))

    def test_duplicado_mensaje_con_la_descripcion_sin_distinguir_mayusculas_ni_espacios(self):
        self.api.create(descripcion="Seguro de Vida", estado="Activo")
        for d in ("SEGURO DE VIDA", " seguro  de vida ", "SeguroDeVida"):
            st, out = self.api.create(descripcion=d, estado="Activo")
            self.assertEqual((st, out["codigo"]), (409, "DUPLICADO"), d)
            self.assertEqual(out["error"], "El registro que intenta cargar ya existe para la llave " + d.strip())
        self.assertEqual(self.api.grid()[1]["total"], 1)

    def test_editar_descripcion_y_duplicado_al_editar(self):
        self.api.create(descripcion="A", estado="Activo")
        self.api.create(descripcion="B", estado="Activo")
        st, out = self.api.update(2, descripcion="B2", estado="Activo", id=9)
        self.assertEqual((st, out["id"], out["descripcion"]), (200, 2, "B2"))
        self.assertEqual(self.api.update(2, descripcion="a", estado="Activo")[0], 409)
        self.assertEqual(self.api.update(8, descripcion="Z", estado="Activo")[0], 404)

    def test_inactivar_con_estado_conserva_el_registro_y_audita(self):
        self.api.create(descripcion="A", estado="Activo")
        self.api.user = "beto.ficticio"
        st, out = self.api.update(1, descripcion="A", estado="Inactivo")  # misma descripcion: no es duplicado de si mismo
        self.assertEqual((st, out["estado"], out["usuario_actualizacion"]), (200, "Inactivo", "beto.ficticio"))
        self.assertEqual(self.api.grid()[1]["total"], 1)  # sigue en la grilla
        edit = self.api.audit()[1]["items"][0]
        self.assertEqual((edit["operacion"], json.loads(edit["valor_anterior"])["estado"], json.loads(edit["valor_nuevo"])["estado"]),
                         ("EDITAR", "Activo", "Inactivo"))

    def test_sin_borrado_fisico(self):
        self.api.create(descripcion="A", estado="Activo")
        st, out = self.api.delete(1)
        self.assertEqual((st, out["codigo"]), (405, "SIN_BORRADO"))
        self.assertIsNotNone(self.api.repo.get(1))
        # defensa en el repositorio aunque el caso de uso se salte
        with self.assertRaises(Exception) as ctx:
            self.api.repo.delete(1, "x")
        self.assertEqual(ctx.exception.status, 405)

    def test_catalogo_para_viv_024_solo_activos_y_tipos_se_conservan(self):
        self.api.create(descripcion="A", estado="Activo")
        self.api.create(descripcion="B", estado="Activo")
        self.api.repo.dependents.append({"tipo_seguro": 1, "seguro_id": 2})  # simula un Tipo Seguro de VIV_024 sobre el seguro 2
        self.assertEqual([i["id"] for i in self.api.call("GET", "get-catalog")[1]["items"]], [1, 2])
        self.api.update(2, descripcion="B", estado="Inactivo")
        self.assertEqual(self.api.call("GET", "get-catalog")[1]["items"], [{"id": 1, "descripcion": "A"}])
        self.assertEqual(self.api.repo.dependents, [{"tipo_seguro": 1, "seguro_id": 2}])  # S023-3: se conservan
        self.assertEqual(self.api.grid(estado="Inactivo")[1]["total"], 1)  # el seguro inactivo sigue consultable (para mostrar su nombre)

    def test_bandera_catalogo_con_todos(self):
        self.api.create(descripcion="A", estado="Inactivo")
        config.FLAGS["SEGURO_CATALOG_ONLY_ACTIVE"] = False
        try:
            self.assertEqual(len(self.api.call("GET", "get-catalog")[1]["items"]), 1)
        finally:
            config.FLAGS["SEGURO_CATALOG_ONLY_ACTIVE"] = True

    def test_grilla_10_por_pagina_orden_por_id_busqueda_y_filtro_de_estado(self):
        api = a.Api("seguros_vivienda")  # 11 ficticios, el K Inactivo
        st, p1 = api.grid()
        self.assertEqual((st, len(p1["items"]), p1["total"], p1["total_pages"]), (200, 10, 11, 2))
        self.assertEqual([i["id"] for i in p1["items"]], list(range(1, 11)))
        self.assertEqual([i["id"] for i in api.grid(page=2)[1]["items"]], [11])
        self.assertEqual(api.grid(estado="Inactivo")[1]["total"], 1)
        self.assertEqual(api.grid(estado="Activo")[1]["total"], 10)
        self.assertEqual(api.grid(estado="x")[0], 400)
        self.assertEqual(api.grid(descripcion="ficticio c")[1]["total"], 1)
        self.assertEqual([i["id"] for i in api.call("GET", "get-catalog")[1]["items"]], list(range(1, 11)))

    def test_no_hay_cargue_excel(self):
        # S023-1: ningun endpoint de cargue para esta tabla
        self.assertEqual(self.api.call("POST", "load-params")[0], 405)


class SegurosHttpTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = local_runner.serve(port=0, admin_repos={"seguros_vivienda": a.make_repo("seguros_vivienda")})
        cls.base = "http://127.0.0.1:%d" % cls.srv.server_address[1]
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.srv.server_close()

    def call(self, method, path, body=None):
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(self.base + path, data=data, method=method, headers={"Content-Type": "application/json", "X-Usuario": "ana.http"})
        try:
            with urllib.request.urlopen(req) as resp:
                return resp.status, json.loads(resp.read())
        except urllib.error.HTTPError as exc:
            return exc.code, json.loads(exc.read())

    def test_flujo_por_http(self):
        t = "?table=seguros_vivienda"
        st, new = self.call("POST", "/api/admin/save-record" + t, {"descripcion": "Seguro nuevo", "estado": "Activo"})
        self.assertEqual((st, new["id"]), (201, 12))
        self.assertEqual(self.call("POST", "/api/admin/save-record" + t, {"descripcion": "SEGURO NUEVO", "estado": "Activo"})[0], 409)
        st, out = self.call("PUT", "/api/admin/save-record%s&id=12" % t, {"descripcion": "Seguro nuevo", "estado": "Inactivo"})
        self.assertEqual((st, out["estado"]), (200, "Inactivo"))
        self.assertEqual(self.call("DELETE", "/api/admin/delete-record%s&id=12" % t)[0], 405)
        st, cat = self.call("GET", "/api/admin/get-catalog" + t)
        self.assertEqual((st, len(cat["items"])), (200, 10))
        st, grid = self.call("GET", "/api/admin/get-table%s&page=2" % t)
        self.assertEqual((st, grid["total"], len(grid["items"])), (200, 12, 2))


if __name__ == "__main__":
    unittest.main()
