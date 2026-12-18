"""HU VIV_016 CoR por PI Vivienda (molde corpi). Cargue Excel, solo consulta (CA7: sin edicion ni borrado manual)."""
import unittest
from decimal import Decimal

import support as s
from param_suite import HttpSuite, ParamSuite


class CorPiTest(ParamSuite, HttpSuite, unittest.TestCase):
    PT = "cor_pi_vivienda"
    TOTAL = 36
    # SP REAL de VIV_016 (no se modifica): en el archivo, mensaje fijo por la llave funcional; contra la tabla, otro mensaje fijo
    DUP_MSG = "El archivo contiene registros duplicados por Segmento, Línea, Rango monto, Rango PI, Subrogación y Estado garantía."
    DUP_TABLE_MSG = "Uno o más registros ya existen para la llave funcional definida."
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
        for field, label, bad in (("rango_pi_inferior", "Rango PI inferior", -0.1), ("rango_pi_inferior", "Rango PI inferior", 1.01),
                                  ("rango_pi_inferior", "Rango PI inferior", "101%"), ("cor_pi_ea", "CoR PI EA", -0.0001),
                                  ("cor_pi_ea", "CoR PI EA", 1.5), ("cor_pi_ea", "CoR PI EA", 12.5)):
            self.assertEqual(self.sp_message([self.rowof(**{field: bad})]), "El campo %s debe estar entre 0%% y 100%%." % label, (field, bad))
        self.assertEqual(self.sp_message([self.rowof(cor_pi_ea="abc")]), self.required_msg())
        self.assertTrue(self.load(self.newrepo(), self.xl([self.rowof(cor_pi_ea=0.123456)])).ok)  # el SP real no documenta limite de decimales

    def test_monto_entero_mayor_o_igual_a_0(self):
        self.assertEqual(self.sp_message([self.rowof(rango_monto_inferior=-1)]), "El campo Rango monto inferior debe ser mayor o igual a 0.")
        for bad in (12.5, "abc"):
            self.assertEqual(self.sp_message([self.rowof(rango_monto_inferior=bad)]), self.required_msg(), bad)
        self.assertTrue(self.load(self.newrepo(), self.xl([self.rowof(rango_monto_inferior=0), self.rowof(rango_monto_inferior="75000000")])).ok)

    def test_subrogacion_si_no_en_varias_formas(self):
        rows = [self.rowof(subrogacion=v, rango_monto_inferior=i) for i, v in enumerate([True, False, "Sí", "si", "SÍ", "No", "no"])]
        repo = self.newrepo()
        self.assertTrue(self.load(repo, self.xl(rows)).ok)
        self.assertEqual([x["subrogacion"] for x in self.snap(repo)], [True, False, True, True, True, False, False])
        for bad in ("Quizás", "S", "verdadero"):  # no son Si/No: el SP los deja NULL y falla el paso 4
            self.assertEqual(self.sp_message([self.rowof(subrogacion=bad)]), self.required_msg(), bad)

    def test_duplicado_con_subrogacion_escrita_distinto(self):
        """True y "Sí" son la misma llave: el SP real devuelve su mensaje fijo."""
        r = self.load(self.newrepo(), self.xl([self.rowof(subrogacion=True), self.rowof(subrogacion="si")]))
        self.assertEqual(s.codes(r), ["LLAVE_DUPLICADA"])
        self.assertEqual(r.errors[0]["mensaje"], self.DUP_MSG)

    def test_duplicado_contra_la_tabla_con_truncate_0_usa_el_otro_mensaje_del_sp_real(self):
        """El cargue de la HU siempre reemplaza (truncate=1); con truncate=0 el SP real compara contra la tabla."""
        import json
        repo = self.newrepo()
        self.assertTrue(self.load(repo, self.xl([self.rowof()])).ok)
        item = dict(Segmento="SEG_FICTICIO_A", Linea="LINEA_FICTICIA_1", RangoMontoInferior=0, RangoPiInferior="5%", Subrogacion="Sí",
                    EstadoGarantia="Nuevo", CorPiEa="2%", UserName="u")
        res = repo.merge(json.dumps([item]), False, "u", "t.xlsx", __import__("datetime").datetime(2026, 12, 18))
        self.assertEqual((res.ok, res.message), (False, self.DUP_TABLE_MSG))
        self.assertEqual(len(self.snap(repo)), 1)

    def test_estado_garantia_contra_catalogo_del_repositorio(self):
        self.assertEqual(self.sp_message([self.rowof(estado_garantia="Semi")]), "Los siguientes estados de garantía no se encuentran parametrizados: Semi")
        self.assertTrue(self.load(self.newrepo(estados_garantia=["Semi"]), self.xl([self.rowof(estado_garantia="Semi")])).ok)

    def test_mismo_registro_con_otro_monto_o_pi_no_es_duplicado(self):
        r = self.load(self.newrepo(), self.xl([self.rowof(), self.rowof(rango_monto_inferior=1), self.rowof(rango_pi_inferior=0.06)]))
        self.assertTrue(r.ok, r.errors)


if __name__ == "__main__":
    unittest.main()
