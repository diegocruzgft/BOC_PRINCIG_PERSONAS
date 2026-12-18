"""HU VIV_016 CoR por PI Vivienda (molde corpi). Cargue Excel, solo consulta (CA7: sin edicion ni borrado manual)."""
import unittest
from decimal import Decimal

import support as s
from param_suite import HttpSuite, ParamSuite


class CorPiTest(ParamSuite, HttpSuite, unittest.TestCase):
    PT = "cor_pi_vivienda"
    TOTAL = 36
    # S0 / S016-1: XXX = los 6 campos de la llave separados por " - "; Subrogacion se muestra Si/No y PI como decimal
    DUP_MSG = "El registro que intenta cargar ya existe para la llave SEG_FICTICIO_B - LINEA_FICTICIA_1 - 0 - 0.1 - No - Usada"
    FIRST = ("SEG_FICTICIO_A", "LINEA_FICTICIA_1", 0, "0", "Sí", "Usada")
    BASE = dict(segmento="SEG_FICTICIO_A", linea="LINEA_FICTICIA_1", rango_monto_inferior=0, rango_pi_inferior=0.05, subrogacion=True,
                estado_garantia="Nuevo", cor_pi_ea=0.02)
    FILTERS = (({"segmento": "seg_ficticio_b"}, 12), ({"linea": "LINEA_FICTICIA_2"}, 21), ({"rango_monto_inferior": 50000000}, 12),
               ({"rango_pi_inferior": "0.05"}, 10), ({"rango_pi_inferior": "5%"}, 10), ({"rango_pi_inferior": 0}, 13),
               ({"subrogacion": "No"}, 17), ({"subrogacion": "si"}, 19), ({"subrogacion": "Sí"}, 19),
               ({"estado_garantia": "nuevo"}, 19), ({"segmento": "SEG_FICTICIO_A", "rango_monto_inferior": 0, "subrogacion": "No"}, 2))

    @staticmethod
    def ORDER(i):  # CA5: Segmento, Linea, Monto (num), PI (num), Subrogacion (Si -> No), Estado garantia (Nuevo -> Usada)
        return (i["segmento"].casefold(), i["linea"].casefold(), i["rango_monto_inferior"], Decimal(i["rango_pi_inferior"]),
                0 if i["subrogacion"] == "Sí" else 1, i["estado_garantia"].casefold())

    def test_orden_de_la_ca5_con_casos_a_mano(self):
        repo = self.newrepo()
        rows = [self.rowof(rango_monto_inferior=100), self.rowof(rango_monto_inferior=9), self.rowof(rango_monto_inferior=9, rango_pi_inferior=0.5),
                self.rowof(rango_monto_inferior=9, subrogacion=False), self.rowof(rango_monto_inferior=9, estado_garantia="Usada"),
                self.rowof(rango_monto_inferior=9, subrogacion=False, estado_garantia="Usada")]
        self.assertTrue(self.load(repo, self.xl(rows)).ok)
        got = [(i["rango_monto_inferior"], i["rango_pi_inferior"], i["subrogacion"], i["estado_garantia"]) for i in self.get(repo)[1]["items"]]
        self.assertEqual(got, [(9, "0.05", "Sí", "Nuevo"), (9, "0.05", "Sí", "Usada"), (9, "0.05", "No", "Nuevo"), (9, "0.05", "No", "Usada"),
                               (9, "0.5", "Sí", "Nuevo"), (100, "0.05", "Sí", "Nuevo")])  # monto 9 < 100 (numerico, no alfabetico)

    def test_pi_y_cor_son_decimales_de_0_a_1_con_4_decimales(self):
        rows = [self.rowof(rango_pi_inferior=0, cor_pi_ea=0), self.rowof(rango_pi_inferior=1, cor_pi_ea=1), self.rowof(rango_pi_inferior="10%", cor_pi_ea="0.1234"),
                self.rowof(rango_pi_inferior="0.0001", cor_pi_ea="100%")]
        repo = self.newrepo()
        r = self.load(repo, self.xl(rows))
        self.assertTrue(r.ok, r.errors)
        self.assertEqual(sorted(x["rango_pi_inferior"] for x in self.snap(repo)), [Decimal(0), Decimal("0.0001"), Decimal("0.1"), Decimal(1)])
        for field, bad in (("rango_pi_inferior", -0.1), ("rango_pi_inferior", 1.01), ("rango_pi_inferior", "101%"), ("rango_pi_inferior", 0.12345),
                           ("cor_pi_ea", -0.0001), ("cor_pi_ea", 1.5), ("cor_pi_ea", 12.5), ("cor_pi_ea", "abc"), ("cor_pi_ea", 0.123456)):
            r = self.load(self.newrepo(), self.xl([self.rowof(**{field: bad})]))
            self.assertEqual(s.codes(r), ["VALOR_INVALIDO"], (field, bad))

    def test_monto_entero_mayor_o_igual_a_0(self):
        for bad in (-1, 12.5, "abc"):
            self.assertEqual(s.codes(self.load(self.newrepo(), self.xl([self.rowof(rango_monto_inferior=bad)]))), ["VALOR_INVALIDO"], bad)
        self.assertTrue(self.load(self.newrepo(), self.xl([self.rowof(rango_monto_inferior=0), self.rowof(rango_monto_inferior="75000000")])).ok)

    def test_subrogacion_si_no_en_varias_formas(self):
        rows = [self.rowof(subrogacion=v, rango_monto_inferior=i) for i, v in enumerate([True, False, "Sí", "si", "SÍ", "No", "no"])]
        repo = self.newrepo()
        self.assertTrue(self.load(repo, self.xl(rows)).ok)
        self.assertEqual([x["subrogacion"] for x in self.snap(repo)], [True, False, True, True, True, False, False])
        for bad in ("Quizás", "S", 1, "verdadero"):
            self.assertEqual(s.codes(self.load(self.newrepo(), self.xl([self.rowof(subrogacion=bad)]))), ["VALOR_INVALIDO"], bad)

    def test_duplicado_con_subrogacion_escrita_distinto(self):
        """True y "Sí" son la misma llave; el mensaje muestra Sí/No."""
        r = self.load(self.newrepo(), self.xl([self.rowof(subrogacion=True), self.rowof(subrogacion="si")]))
        self.assertEqual(s.codes(r), ["LLAVE_DUPLICADA"])
        self.assertTrue(r.errors[0]["mensaje"].endswith("SEG_FICTICIO_A - LINEA_FICTICIA_1 - 0 - 0.05 - Sí - Nuevo"))

    def test_estado_garantia_contra_catalogo_del_repositorio(self):
        self.assertEqual(s.codes(self.load(self.newrepo(), self.xl([self.rowof(estado_garantia="Semi")]))), ["FUERA_DE_CATALOGO"])
        self.assertTrue(self.load(self.newrepo(estados_garantia=["Semi"]), self.xl([self.rowof(estado_garantia="Semi")])).ok)

    def test_mismo_registro_con_otro_monto_o_pi_no_es_duplicado(self):
        r = self.load(self.newrepo(), self.xl([self.rowof(), self.rowof(rango_monto_inferior=1), self.rowof(rango_pi_inferior=0.06)]))
        self.assertTrue(r.ok, r.errors)


if __name__ == "__main__":
    unittest.main()
