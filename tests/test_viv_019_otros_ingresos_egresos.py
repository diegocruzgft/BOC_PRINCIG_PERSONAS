"""HU VIV_019 Otros ingresos y egresos EA (molde oie). Cargue Excel, solo consulta."""
import unittest
from decimal import Decimal

import support as s
from param_suite import HttpSuite, ParamSuite


class OtrosIngresosEgresosTest(ParamSuite, HttpSuite, unittest.TestCase):
    PT = "otros_ing_egr_vivienda"
    TOTAL = 36
    # S0: Segmento - Linea - Rango_plazo_inferior - Rango_monto_inferior
    DUP_MSG = "El registro que intenta cargar ya existe para la llave SEG_FICTICIO_C - LINEA_FICTICIA_2 - 180 - 50000000"
    FIRST = ("SEG_FICTICIO_A", "LINEA_FICTICIA_1", 60, 0)
    BASE = dict(segmento="SEG_FICTICIO_A", linea="LINEA_FICTICIA_1", rango_plazo_inferior=60, rango_monto_inferior=0, otros_ingresos_egresos_ea=0.01)
    FILTERS = (({"segmento": "seg_ficticio_b"}, 12), ({"linea": "fict"}, 36), ({"rango_plazo_inferior": 120}, 12), ({"rango_monto_inferior": 50000000}, 18),
               ({"segmento": "SEG_FICTICIO_A", "linea": "LINEA_FICTICIA_2", "rango_plazo_inferior": 180, "rango_monto_inferior": 0}, 1))

    @staticmethod
    def ORDER(i):  # CA4: Segmento y Linea alfabetico; Plazo y Monto numerico; todo ascendente
        return (i["segmento"].casefold(), i["linea"].casefold(), i["rango_plazo_inferior"], i["rango_monto_inferior"])

    def test_orden_numerico_no_alfabetico(self):
        repo = self.newrepo()
        self.assertTrue(self.load(repo, self.xl([self.rowof(rango_plazo_inferior=120, rango_monto_inferior=9), self.rowof(rango_monto_inferior=100),
                                                 self.rowof(rango_monto_inferior=20)])).ok)
        self.assertEqual([(i["rango_plazo_inferior"], i["rango_monto_inferior"]) for i in self.get(repo)[1]["items"]], [(60, 20), (60, 100), (120, 9)])

    def test_valor_con_signo_de_menos_100_a_100_por_ciento(self):
        """S019-3: se guarda con su signo; ingreso o egreso lo interpreta el calculo."""
        vals = [-1, 1, 0, -0.0001, "-100%", "100%", "12.5%", 0.05]
        rows = [self.rowof(rango_monto_inferior=i, otros_ingresos_egresos_ea=v) for i, v in enumerate(vals)]
        repo = self.newrepo()
        self.assertTrue(self.load(repo, self.xl(rows)).ok)
        self.assertEqual([x["otros_ingresos_egresos_ea"] for x in self.snap(repo)],
                         [Decimal(-1), Decimal(1), Decimal(0), Decimal("-0.0001"), Decimal(-1), Decimal(1), Decimal("0.125"), Decimal("0.05")])
        for bad in (1.01, -1.01, 5, "101%", "abc", "0,5"):
            self.assertEqual(s.codes(self.load(self.newrepo(), self.xl([self.rowof(otros_ingresos_egresos_ea=bad)]))), ["VALOR_INVALIDO"], bad)

    def test_redondeo_a_4_decimales_segun_la_hu(self):
        """La HU dice «redondeo a 4 decimales»: se redondea (mitad hacia arriba) en lugar de rechazar, a diferencia de las otras HU."""
        rows = [self.rowof(rango_monto_inferior=0, otros_ingresos_egresos_ea=0.12345), self.rowof(rango_monto_inferior=1, otros_ingresos_egresos_ea=-0.12345),
                self.rowof(rango_monto_inferior=2, otros_ingresos_egresos_ea="12.3456%"), self.rowof(rango_monto_inferior=3, otros_ingresos_egresos_ea=0.99999)]
        repo = self.newrepo()
        self.assertTrue(self.load(repo, self.xl(rows)).ok)
        self.assertEqual([x["otros_ingresos_egresos_ea"] for x in self.snap(repo)], [Decimal("0.1235"), Decimal("-0.1235"), Decimal("0.1235"), Decimal(1)])
        # el redondeo ocurre antes de validar el rango
        self.assertTrue(self.load(self.newrepo(), self.xl([self.rowof(otros_ingresos_egresos_ea=1.00004)])).ok)
        self.assertEqual(s.codes(self.load(self.newrepo(), self.xl([self.rowof(otros_ingresos_egresos_ea=1.00005)]))), ["VALOR_INVALIDO"])

    def test_plazo_se_valida_contra_producto_plazos(self):
        """Rango_plazo_inferior: Producto/plazos (VIV_012), como VIV_018."""
        self.assertEqual(s.codes(self.load(self.newrepo(), self.xl([self.rowof(rango_plazo_inferior=61)]))), ["FUERA_DE_CATALOGO"])
        self.assertTrue(self.load(self.newrepo(plazos={"VIVIENDA": [61]}), self.xl([self.rowof(rango_plazo_inferior=61)])).ok)

    def test_s019_2_duplicados_solo_dentro_del_archivo_y_s019_1_reemplazo_total(self):
        """Lo ya cargado no cuenta como duplicado: el archivo nuevo reemplaza todo (no hay reemplazo «por producto»)."""
        repo = self.newrepo()
        self.assertTrue(self.load(repo, self.xl([self.rowof(otros_ingresos_egresos_ea=0.01), self.rowof(rango_monto_inferior=5)])).ok)
        r = self.load(repo, self.xl([self.rowof(otros_ingresos_egresos_ea=0.02)]))  # misma llave que un registro ya cargado
        self.assertTrue(r.ok, r.errors)
        self.assertEqual((r.loaded, r.replaced), (1, 2))
        self.assertEqual([x["otros_ingresos_egresos_ea"] for x in self.snap(repo)], [Decimal("0.02")])

    def test_monto_entero_mayor_o_igual_a_0(self):
        for bad in (-1, 0.5, "abc"):
            self.assertEqual(s.codes(self.load(self.newrepo(), self.xl([self.rowof(rango_monto_inferior=bad)]))), ["VALOR_INVALIDO"], bad)


if __name__ == "__main__":
    unittest.main()
