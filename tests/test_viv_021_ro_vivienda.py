"""HU VIV_021 RO Vivienda (molde tp / ctp): Rentabilidad_objetivo y Cumplimiento_RO. Cargue Excel, solo consulta."""
import unittest
from decimal import Decimal

import support as s
from param_suite import IN_MEMORY, HttpSuite, ParamSuite
from api.home_loan_params_controller import LOAD_USE_CASES


class RoViviendaTest(ParamSuite, HttpSuite, unittest.TestCase):
    PT = "ro_vivienda"
    TOTAL = 36
    # S0: los 9 campos de la llave (CA2) separados por " - "
    DUP_MSG = ("El registro que intenta cargar ya existe para la llave SEG_FICTICIO_C - LINEA_FICTICIA_2 - DESTINO_FICTICIO_2 - TASA_FICTICIA_FIJA"
               " - 0 - 0 - 120 - CLUSTER_FICTICIO_B - RANGO_FICTICIO_1")
    FIRST = ("SEG_FICTICIO_A", "LINEA_FICTICIA_1", "DESTINO_FICTICIO_1", "TASA_FICTICIA_FIJA", 0, 0, 60, "CLUSTER_FICTICIO_B", "RANGO_FICTICIO_2")
    BASE = dict(segmento="SEG_FICTICIO_A", linea="LINEA_FICTICIA_1", destino="DESTINO_FICTICIO_1", tipo_tasa="TASA_FICTICIA_FIJA",
                rango_score_inferior=0, rango_monto_inferior=0, rango_plazo_inferior=60, cluster="CLUSTER_FICTICIO_A", rango_cluster="RANGO_FICTICIO_1",
                rentabilidad_objetivo=0.1, cumplimiento_ro=0.02)
    # CA4: filtros por Segmento, Linea, Destino, Tipo tasa, Cluster y Rango cluster
    FILTERS = (({"segmento": "seg_ficticio_c"}, 11), ({"linea": "LINEA_FICTICIA_2"}, 20), ({"destino": "destino_ficticio_1"}, 18),
               ({"tipo_tasa": "variable"}, 21), ({"cluster": "cluster_ficticio_b"}, 18), ({"rango_cluster": "rango_ficticio_2"}, 13),
               ({"segmento": "SEG_FICTICIO_A", "destino": "DESTINO_FICTICIO_1", "cluster": "CLUSTER_FICTICIO_B"}, 5))

    @staticmethod
    def ORDER(i):  # Segmento, Linea, Destino, Tipo tasa (alfabetico); Score, Monto, Plazo (numerico); Cluster, Rango (alfabetico)
        return (i["segmento"].casefold(), i["linea"].casefold(), i["destino"].casefold(), i["tipo_tasa"].casefold(), i["rango_score_inferior"],
                i["rango_monto_inferior"], i["rango_plazo_inferior"], i["cluster"].casefold(), i["rango_cluster"].casefold())

    def test_filtros_solo_los_6_de_la_hu(self):
        """Score, monto y plazo NO son filtros de esta HU (CA4): se ignoran si llegan."""
        repo = self.newrepo()
        self.assertTrue(self.load(repo, self.fx("valido")).ok)
        self.assertEqual(self.get(repo, rango_score_inferior=500)[1]["total"], 36)
        self.assertEqual(self.get(repo, rango_plazo_inferior="abc")[1]["total"], 36)

    def test_orden_score_monto_plazo_numerico(self):
        repo = self.newrepo()
        rows = [self.rowof(rango_score_inferior=700), self.rowof(rango_score_inferior=70, rango_monto_inferior=100), self.rowof(rango_score_inferior=70, rango_monto_inferior=9),
                self.rowof(rango_score_inferior=70, rango_monto_inferior=9, rango_plazo_inferior=6)]
        self.assertTrue(self.load(repo, self.xl(rows)).ok)
        got = [(i["rango_score_inferior"], i["rango_monto_inferior"], i["rango_plazo_inferior"]) for i in self.get(repo)[1]["items"]]
        self.assertEqual(got, [(70, 9, 6), (70, 9, 60), (70, 100, 60), (700, 0, 60)])

    def test_las_dos_columnas_de_porcentaje_con_rango_de_menos_100_a_100(self):
        rows = [self.rowof(rango_score_inferior=0, rentabilidad_objetivo=-1, cumplimiento_ro=1), self.rowof(rango_score_inferior=1, rentabilidad_objetivo="12.5%", cumplimiento_ro="-3.25%"),
                self.rowof(rango_score_inferior=2, rentabilidad_objetivo=0, cumplimiento_ro=0)]
        repo = self.newrepo()
        self.assertTrue(self.load(repo, self.xl(rows)).ok)
        got = [(x["rentabilidad_objetivo"], x["cumplimiento_ro"]) for x in self.snap(repo)]
        self.assertEqual(got, [(Decimal(-1), Decimal(1)), (Decimal("0.125"), Decimal("-0.0325")), (Decimal(0), Decimal(0))])
        for field in ("rentabilidad_objetivo", "cumplimiento_ro"):
            for bad in (1.01, -1.01, 5, "101%", "abc", 0.12345):
                r = self.load(self.newrepo(), self.xl([self.rowof(**{field: bad})]))
                self.assertEqual(s.codes(r), ["VALOR_INVALIDO"], (field, bad))
                self.assertIn(config_header(self, field), r.errors[0]["mensaje"])

    def test_score_y_plazo_de_0_a_1000_y_monto_mayor_o_igual_a_0(self):
        for field in ("rango_score_inferior", "rango_plazo_inferior"):
            for bad in (-1, 1001, 0.5):
                self.assertEqual(s.codes(self.load(self.newrepo(), self.xl([self.rowof(**{field: bad})]))), ["VALOR_INVALIDO"], (field, bad))
            self.assertTrue(self.load(self.newrepo(), self.xl([self.rowof(**{field: 1000})])).ok)
        self.assertEqual(s.codes(self.load(self.newrepo(), self.xl([self.rowof(rango_monto_inferior=-1)]))), ["VALOR_INVALIDO"])

    def test_falta_una_de_las_dos_columnas_de_porcentaje(self):
        """Estructura: si falta Cumplimiento_RO se rechaza (viaja con la RO, S021-1)."""
        cols = self.fx("columna_faltante")
        r = self.load(self.newrepo(), cols)
        self.assertEqual(s.codes(r), ["COLUMNA_FALTANTE"])
        self.assertIn("Cumplimiento_RO", r.errors[0]["mensaje"])

    def test_s021_1_cumplimiento_ro_y_ajuste_son_parametros_distintos(self):
        """Cargar RO no toca el Ajuste_Cumplimiento_RO (VIV_022) y viceversa: son tipos de parametro separados, cada uno con su
        entidad, su repositorio y su tabla."""
        self.assertNotIn("ajuste_cumplimiento_ro", [c.attr for c in LOAD_USE_CASES["ro_vivienda"].COLUMNS])
        self.assertIn("cumplimiento_ro", [c.attr for c in LOAD_USE_CASES["ro_vivienda"].COLUMNS])
        repo_ro, repo_aj = IN_MEMORY["ro_vivienda"](), IN_MEMORY["cumplimiento_ro_vivienda"]()
        self.assertIsNot(type(repo_ro).ENTITY, type(repo_aj).ENTITY)
        s.load(repo_ro, self.fx("valido"), param_type="ro_vivienda")
        s.load(repo_aj, s.fixture("cumplimiento_ro_vivienda_valido.xlsx"), param_type="cumplimiento_ro_vivienda")
        s.load(repo_ro, self.xl([self.rowof()]), param_type="ro_vivienda")  # reemplaza solo RO
        self.assertEqual(len(s.snapshot(repo_ro)), 1)
        self.assertEqual(len(s.snapshot(repo_aj)), 36)

    def test_s021_3_sin_validar_coherencia_entre_rangos(self):
        rows = [self.rowof(rango_score_inferior=500), self.rowof(rango_score_inferior=100), self.rowof(rango_score_inferior=100 + 1)]
        self.assertTrue(self.load(self.newrepo(), self.xl(rows)).ok)

    def test_la_llave_incluye_los_9_campos(self):
        variantes = [self.rowof(segmento="SEG_FICTICIO_B"), self.rowof(linea="LINEA_FICTICIA_2"), self.rowof(destino="DESTINO_FICTICIO_2"),
                     self.rowof(tipo_tasa="TASA_FICTICIA_VARIABLE"), self.rowof(rango_score_inferior=1), self.rowof(rango_monto_inferior=1),
                     self.rowof(rango_plazo_inferior=61), self.rowof(cluster="CLUSTER_FICTICIO_B"), self.rowof(rango_cluster="RANGO_FICTICIO_2")]
        r = self.load(self.newrepo(), self.xl([self.rowof()] + variantes))
        self.assertTrue(r.ok, r.errors)
        self.assertEqual(r.loaded, 10)


def config_header(test, field):
    return test.headers[[c.attr for c in test.uc.COLUMNS].index(field)]


if __name__ == "__main__":
    unittest.main()
