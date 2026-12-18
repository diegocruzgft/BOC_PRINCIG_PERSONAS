"""HU VIV_014 Factor Ajuste FTP (molde ftp). Cargue Excel MAS edicion manual de registros existentes (CA6)."""
import json
import unittest
import urllib.error
from decimal import Decimal

import support as s
from api import home_loan_params_controller as handlers
from param_suite import HttpSuite, ParamSuite


class FactorAjusteFtpTest(ParamSuite, HttpSuite, unittest.TestCase):
    PT = "factor_ajuste_ftp_vivienda"
    TOTAL = 16
    READ_ONLY = False
    KEYF, KEYCAT, ALTS = "producto", "productos", ("PRODUCTO_FICTICIO_A", "PRODUCTO_FICTICIO_A")
    EXTRA_REPO = {"plazos": {"NO_EXISTE": [60]}}
    # SP REAL de VIV_014 (no se modifica): "...para el producto <producto>" (solo el producto del primer duplicado)
    DUP_MSG = "El registro que intenta cargar ya existe para el producto VIVIENDA"
    FIRST = ("PRODUCTO_FICTICIO_A", "TASA_FICTICIA_FIJA", 60)
    BASE = dict(producto="VIVIENDA", tipo_tasa="TASA_FICTICIA_FIJA", plazo=60, factor_ajuste_ftp=0.01)
    FILTERS = (({"producto": "vivienda"}, 8), ({"producto": "producto_ficticio"}, 8), ({"tipo_tasa": "fija"}, 8), ({"plazo": 120}, 6),
               ({"producto": "VIVIENDA", "tipo_tasa": "FIJA", "plazo": 60}, 1))

    @staticmethod
    def ORDER(i):  # CA4: Producto asc, Tipo Tasa asc, Plazo numerico asc
        return (i["producto"].casefold(), i["tipo_tasa"].casefold(), i["plazo"])

    # ---- carga (CA2, CA5)
    def test_plazo_debe_existir_para_ese_producto(self):
        """Plazo: Producto/plazos (VIV_012): el PAR producto-plazo debe existir. 240 existe para VIVIENDA y B, no para A."""
        ok = self.load(self.newrepo(), self.xl([self.rowof(plazo=240), self.rowof(producto="PRODUCTO_FICTICIO_B", plazo=240)]))
        self.assertTrue(ok.ok, ok.errors)
        # paso 9 del SP real
        self.assertEqual(self.sp_message([self.rowof(producto="PRODUCTO_FICTICIO_A", plazo=240)]),
                         "Existen plazos que no están parametrizados para el producto: PRODUCTO_FICTICIO_A - plazo 240")
        # producto inexistente: un solo mensaje (paso 7), no tambien el del plazo
        self.assertEqual(self.sp_message([self.rowof(producto="NO_EXISTE")]), "Los siguientes productos no se encuentran parametrizados: NO_EXISTE")
        self.assertEqual(self.sp_message([self.rowof(tipo_tasa="NO_EXISTE")]), "Los siguientes tipos de tasa no se encuentran parametrizados: NO_EXISTE")

    def test_factor_de_menos_100_a_100_acepta_negativos(self):
        rows = [self.rowof(factor_ajuste_ftp=v, plazo=p) for v, p in ((-1, 60), (1, 120), (0, 180), (-0.0001, 240), ("-12.5%", 60 + 0))]
        rows[4] = self.rowof(factor_ajuste_ftp="-12.5%", tipo_tasa="TASA_FICTICIA_VARIABLE")
        repo = self.newrepo()
        self.assertTrue(self.load(repo, self.xl(rows)).ok)
        self.assertEqual(sorted(x["factor_ajuste_ftp"] for x in self.snap(repo)), [Decimal(-1), Decimal("-0.125"), Decimal("-0.0001"), Decimal(0), Decimal(1)])
        for bad in (1.0001, -1.0001, 5, "101%"):  # paso 5 del SP real
            self.assertEqual(self.sp_message([self.rowof(factor_ajuste_ftp=bad)]), "El factor de ajuste FTP debe estar entre -100% y 100%.", bad)
        self.assertEqual(self.sp_message([self.rowof(factor_ajuste_ftp="abc")]), self.required_msg())            # paso 4
        self.assertEqual(self.sp_message([self.rowof(plazo=0)]), self.required_msg())                            # plazo <= 0 (paso 4)
        # la referencia del SP real no documenta limite de decimales: no se rechaza (la columna es decimal(9,6))
        self.assertTrue(self.load(self.newrepo(), self.xl([self.rowof(factor_ajuste_ftp=0.12345)])).ok)

    # ---- edicion manual (CA6, S014-2, S014-3)
    KEY = dict(producto="VIVIENDA", tipo_tasa="TASA_FICTICIA_FIJA", plazo=60)

    def loaded(self):
        repo = self.newrepo()
        self.assertTrue(self.load(repo, self.fx("valido"), user="ana.ficticia").ok)
        return repo

    def edit(self, repo, key=None, changes=None, user="beto.editor"):
        return handlers.update_param({self.PT: repo}, {"paramType": self.PT}, {"x-usuario": user},
                                     json.dumps({"clave": key or self.KEY, "cambios": changes or {"factor_ajuste_ftp": "0.0500"}}).encode())

    def test_edicion_actualiza_el_valor_con_trazabilidad(self):
        repo = self.loaded()
        antes = {(x["producto"], x["tipo_tasa"], x["plazo"]): x["factor_ajuste_ftp"] for x in self.snap(repo)}
        st, out = self.edit(repo, changes={"factor_ajuste_ftp": "5%"})
        self.assertEqual((st, out["registro"]["factor_ajuste_ftp"]), (200, "0.05"))
        despues = {(x["producto"], x["tipo_tasa"], x["plazo"]): x["factor_ajuste_ftp"] for x in self.snap(repo)}
        k = ("VIVIENDA", "TASA_FICTICIA_FIJA", 60)
        self.assertEqual(despues[k], Decimal("0.05"))
        self.assertEqual({a: b for a, b in despues.items() if a != k}, {a: b for a, b in antes.items() if a != k})  # el resto no cambia
        self.assertEqual(len(despues), 16)
        # CA1: ultima actualizacion exitosa (incluye la edicion) con usuario, fecha y hora
        last = repo.get_last_load()
        self.assertEqual(last.usuario, "beto.editor")
        self.assertEqual(self.get(repo)[1]["ultimo_cargue"]["usuario"], "beto.editor")
        # auditoria: valor anterior y nuevo
        a = repo.get_audit(1, 10)[0][0]
        self.assertEqual((a.resultado, a.usuario), ("EDICION", "beto.editor"))
        self.assertIn("factor_ajuste_ftp: %s -> 0.05" % antes[k], a.detalle)

    def test_edicion_con_las_mismas_validaciones_del_cargue(self):
        repo = self.loaded()
        for bad in (1.0001, "-100.01%", "abc", 0.12345, "", None):
            st, out = self.edit(repo, changes={"factor_ajuste_ftp": bad})
            self.assertEqual(st, 422, bad)
            self.assertEqual(out["errores"][0]["codigo"], "VALOR_INVALIDO")
        self.assertEqual(self.edit(repo, changes={"factor_ajuste_ftp": -1})[0], 200)
        self.assertEqual(self.edit(repo, changes={"factor_ajuste_ftp": "100%"})[0], 200)
        self.assertEqual(repo.get_audit(1, 50)[1], 1 + 2)  # el cargue + las 2 ediciones validas; las rechazadas no se auditan

    def test_s014_2_no_se_crean_registros_ni_se_cambia_la_llave(self):
        repo = self.loaded()
        n = len(self.snap(repo))
        st, out = self.edit(repo, key=dict(self.KEY, plazo=999))          # llave inexistente
        self.assertEqual(st, 404)
        st, out = self.edit(repo, key=dict(self.KEY, producto="PRODUCTO_FICTICIO_A", plazo=240))  # par inexistente en los datos
        self.assertEqual(st, 404)
        for campo in ("plazo", "producto", "tipo_tasa"):                    # campos de la llave: no editables
            st, out = self.edit(repo, changes={campo: "x"})
            self.assertEqual(st, 400, campo)
            self.assertIn("Campo no editable", out["error"])
        self.assertEqual(self.edit(repo, key={"producto": "VIVIENDA"})[0], 422)  # llave incompleta
        self.assertEqual(handlers.update_param({self.PT: repo}, {"paramType": self.PT}, {}, b"{")[0], 400)
        self.assertEqual(handlers.update_param({self.PT: repo}, {"paramType": self.PT}, {}, json.dumps({"clave": self.KEY, "cambios": {}}).encode())[0], 400)
        self.assertEqual(len(self.snap(repo)), n)

    def test_edicion_encuentra_el_registro_sin_distinguir_mayusculas_de_la_llave(self):
        repo = self.loaded()
        self.assertEqual(self.edit(repo, key=dict(self.KEY, producto="vivienda", tipo_tasa="tasa_ficticia_fija"))[0], 200)

    def test_s014_3_un_nuevo_excel_reemplaza_incluidas_las_ediciones_y_la_auditoria_las_conserva(self):
        repo = self.loaded()
        self.edit(repo, changes={"factor_ajuste_ftp": "0.0999"})
        r = self.load(repo, self.fx("valido"), user="carla.ficticia")
        self.assertTrue(r.ok, r.errors)
        k = ("VIVIENDA", "TASA_FICTICIA_FIJA", 60)
        got = {(x["producto"], x["tipo_tasa"], x["plazo"]): x["factor_ajuste_ftp"] for x in self.snap(repo)}
        self.assertEqual(got[k], Decimal("-0.08"))  # el valor del Excel, no la edicion
        resultados = [a.resultado for a in repo.get_audit(1, 50)[0]]
        self.assertEqual(resultados, ["EXITOSO", "EDICION", "EXITOSO"])  # el historial se conserva
        self.assertEqual(repo.get_last_load().usuario, "carla.ficticia")

    def test_cargue_rechazado_no_pisa_las_ediciones(self):
        repo = self.loaded()
        self.edit(repo, changes={"factor_ajuste_ftp": "0.0999"})
        self.assertFalse(self.load(repo, self.fx("duplicados")).ok)
        got = {(x["producto"], x["tipo_tasa"], x["plazo"]): x["factor_ajuste_ftp"] for x in self.snap(repo)}
        self.assertEqual(got[("VIVIENDA", "TASA_FICTICIA_FIJA", 60)], Decimal("0.0999"))

    def test_grilla_muestra_la_edicion_y_el_orden_no_cambia(self):
        repo = self.loaded()
        self.edit(repo, changes={"factor_ajuste_ftp": "0.0999"})
        items = [i for p in (1, 2) for i in self.get(repo, page=p)[1]["items"]]
        keys = [self.ORDER(i) for i in items]
        self.assertEqual(keys, sorted(keys))
        edited = [i for i in items if (i["producto"], i["tipo_tasa"], i["plazo"]) == ("VIVIENDA", "TASA_FICTICIA_FIJA", 60)]
        self.assertEqual(edited[0]["factor_ajuste_ftp"], "0.0999")

    # ---- HTTP
    def put(self, key, changes, user="beto.http"):
        return self.call("PUT", "/api/update-param?paramType=" + self.PT, json.dumps({"clave": key, "cambios": changes}).encode(),
                         {"Content-Type": "application/json", "X-Usuario": user})

    def test_http_edicion_y_sin_crear_ni_borrar(self):
        q = "?paramType=" + self.PT
        self.call("POST", "/sandbox/reset")  # el servidor se comparte entre pruebas de la clase
        body, h = self.multipart("ok.xlsx", self.fx("valido"))
        self.assertEqual(self.call("POST", "/api/load-params" + q, body, h)[0], 200)
        st, out = self.put(self.KEY, {"factor_ajuste_ftp": "0.0123"})
        self.assertEqual((st, out["registro"]["factor_ajuste_ftp"], out["ultima_actualizacion"]["usuario"]), (200, "0.0123", "beto.http"))
        self.assertEqual(self.put(dict(self.KEY, plazo=999), {"factor_ajuste_ftp": 0.1})[0], 404)
        self.assertEqual(self.put(self.KEY, {"factor_ajuste_ftp": 7})[0], 422)
        st, grid = self.call("GET", "/api/get-params" + q + "&producto=vivienda&tipo_tasa=fija&plazo=60")
        self.assertEqual((grid["total"], grid["items"][0]["factor_ajuste_ftp"]), (1, "0.0123"))
        st, audit = self.call("GET", "/api/get-audit" + q)
        self.assertEqual([a["resultado"] for a in audit["items"]][:2], ["EDICION", "EXITOSO"])
        # no hay borrado ni creacion a mano
        for method in ("DELETE", "PATCH"):
            req = urllib.request.Request(self.base + "/api/update-param" + q, method=method)
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                urllib.request.urlopen(req)
            self.assertIn(ctx.exception.code, (404, 405, 501))
        st, grid = self.call("GET", "/api/get-params" + q)
        self.assertEqual(grid["total"], 16)

    def test_meta_marca_el_campo_editable(self):
        st, meta = self.call("GET", "/sandbox/meta")
        mine = next(m for m in meta if m["paramType"] == self.PT)
        self.assertEqual(mine["editable"], ["factor_ajuste_ftp"])
        self.assertTrue(all(m["editable"] == [] for m in meta if m["paramType"] != self.PT))


import urllib.request  # noqa: E402  (al final: solo lo usa test_http_edicion_y_sin_crear_ni_borrar)

if __name__ == "__main__":
    unittest.main()
