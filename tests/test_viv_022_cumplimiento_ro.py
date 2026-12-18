"""HU VIV_022 Cumplimiento RO Vivienda (Ajuste_Cumplimiento_RO). Cargue Excel, solo consulta."""
import unittest
from decimal import Decimal

import support as s
from param_suite import HttpSuite, ParamSuite


class CumplimientoRoTest(ParamSuite, HttpSuite, unittest.TestCase):
    PT = "cumplimiento_ro_vivienda"
    TOTAL = 36
    # S0 v2 (SP nuevo): llave de 6 campos en el orden de la HU, con su etiqueta
    DUP_MSG = ("El registro que intenta cargar ya existe para la llave Segmento=SEG_FICTICIO_B, Línea=LINEA_FICTICIA_1, Destino=DESTINO_FICTICIO_1, "
               "Tipo tasa=TASA_FICTICIA_VARIABLE, Clúster=CLUSTER_FICTICIO_B, Rango clúster=RANGO_FICTICIO_2")
    FIRST = ("SEG_FICTICIO_A", "LINEA_FICTICIA_1", "DESTINO_FICTICIO_1", "TASA_FICTICIA_FIJA", "CLUSTER_FICTICIO_B", "RANGO_FICTICIO_1")
    BASE = dict(segmento="SEG_FICTICIO_A", linea="LINEA_FICTICIA_1", destino="DESTINO_FICTICIO_1", tipo_tasa="TASA_FICTICIA_FIJA",
                cluster="CLUSTER_FICTICIO_A", rango_cluster="RANGO_FICTICIO_1", ajuste_cumplimiento_ro=0.01)
    FILTERS = (({"segmento": "seg_ficticio_b"}, 11), ({"linea": "fict"}, 36), ({"linea": "LINEA_FICTICIA_2"}, 15),
               ({"destino": "destino_ficticio_1"}, 16), ({"tipo_tasa": "variable"}, 16), ({"cluster": "cluster_ficticio_a"}, 14),
               ({"rango_cluster": "rango_ficticio_2"}, 21),
               ({"segmento": "SEG_FICTICIO_A", "tipo_tasa": "FIJA", "cluster": "CLUSTER_FICTICIO_B"}, 4))

    @staticmethod
    def ORDER(i):  # CA4: los 6 campos de la llave, alfabetico ascendente
        return tuple(i[f].casefold() for f in ("segmento", "linea", "destino", "tipo_tasa", "cluster", "rango_cluster"))

    def test_ajuste_acepta_negativos_cero_positivos_y_limites(self):
        """-100 % a 100 %, 4 decimales; acepta positivos, negativos y cero."""
        vals = [-1, 1, 0, -0.0001, 0.9999, "-100%", "100%", "12.5%", "0.1234", 0.05]
        rows = [self.rowof(segmento=("SEG_FICTICIO_A", "SEG_FICTICIO_B", "SEG_FICTICIO_C")[i % 3], destino="DESTINO_FICTICIO_%d" % (1 + (i // 3) % 2),
                           cluster="CLUSTER_FICTICIO_%s" % "AB"[i // 6], ajuste_cumplimiento_ro=v) for i, v in enumerate(vals)]
        repo = self.newrepo()
        r = self.load(repo, self.xl(rows))
        self.assertTrue(r.ok, r.errors)
        got = sorted(x["ajuste_cumplimiento_ro"] for x in self.snap(repo))
        self.assertEqual(got, sorted([Decimal(-1), Decimal(1), Decimal(0), Decimal("-0.0001"), Decimal("0.9999"), Decimal(-1),
                                      Decimal(1), Decimal("0.125"), Decimal("0.1234"), Decimal("0.05")]))

    def test_ajuste_fuera_de_rango_o_con_mas_de_4_decimales(self):
        for bad in (1.0001, -1.0001, 5, "101%"):  # paso 5: rango
            self.assertEqual(self.sp_message([self.rowof(ajuste_cumplimiento_ro=bad)]), "El campo Ajuste Cumplimiento RO debe estar entre -100% y 100%.", bad)
        for bad in (0.12345, "12.345%"):  # paso 5: 4 decimales
            self.assertEqual(self.sp_message([self.rowof(ajuste_cumplimiento_ro=bad)]), "El campo Ajuste Cumplimiento RO admite máximo 4 decimales.", bad)
        for bad in ("abc", "True"):  # paso 4: tipo
            self.assertEqual(self.sp_message([self.rowof(ajuste_cumplimiento_ro=bad)]), self.required_msg(), bad)
        # el SP cambia la coma por punto: "0,5" se acepta (antes se rechazaba)
        self.assertTrue(self.load(self.newrepo(), self.xl([self.rowof(ajuste_cumplimiento_ro="0,5")])).ok)

    def test_grilla_muestra_el_ajuste_como_decimal_de_4_decimales(self):
        repo = self.newrepo()
        self.load(repo, self.xl([self.rowof(ajuste_cumplimiento_ro="12.5%"), self.rowof(cluster="CLUSTER_FICTICIO_B", ajuste_cumplimiento_ro=-0.0500)]))
        got = [i["ajuste_cumplimiento_ro"] for i in self.get(repo)[1]["items"]]
        self.assertEqual(got, ["0.125", "-0.05"])

    def test_mismo_segmento_con_otro_destino_no_es_duplicado(self):
        r = self.load(self.newrepo(), self.xl([self.rowof(), self.rowof(destino="DESTINO_FICTICIO_2"), self.rowof(rango_cluster="RANGO_FICTICIO_2")]))
        self.assertTrue(r.ok, r.errors)


if __name__ == "__main__":
    unittest.main()
