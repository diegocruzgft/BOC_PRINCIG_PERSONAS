"""HU VIV_015 CoR por Score Vivienda (molde cor). Cargue Excel, solo consulta."""
import unittest
from decimal import Decimal

import support as s
from param_suite import HttpSuite, ParamSuite


class CorScoreTest(ParamSuite, HttpSuite, unittest.TestCase):
    PT = "cor_score_vivienda"
    TOTAL = 36
    # SP REAL de VIV_015 (no se modifica): formato S0 v2 con las etiquetas del SP real (Plazo, Monto, Score, Estado)
    DUP_MSG = "El registro que intenta cargar ya existe para la llave Segmento=SEG_FICTICIO_A, Línea=LINEA_FICTICIA_1, Plazo=12, Monto=50000000, Score=500, Subrogación=No, Estado=Nuevo"
    FIRST = ("SEG_FICTICIO_A", "LINEA_FICTICIA_1", 12, 0, 0, "No", "Nuevo")
    BASE = dict(segmento="SEG_FICTICIO_A", linea="LINEA_FICTICIA_1", rango_plazo_inferior=12, rango_monto_inferior=0, rango_score_inferior=0,
                subrogacion=True, estado_garantia="Nuevo", cor_score_ea=0.03)
    FILTERS = (({"segmento": "seg_ficticio_c"}, 8), ({"linea": "LINEA_FICTICIA_2"}, 18), ({"rango_plazo_inferior": 60}, 21),
               ({"rango_monto_inferior": 0}, 18), ({"rango_score_inferior": 500}, 19), ({"subrogacion": "No"}, 17),
               ({"subrogacion": "Sí"}, 19), ({"estado_garantia": "usada"}, 17),
               ({"segmento": "SEG_FICTICIO_A", "rango_plazo_inferior": 12, "subrogacion": "No"}, 2))

    @staticmethod
    def ORDER(i):
        """S015-1 (tabla de ordenamiento): Segmento, Linea, Monto, Score, Subrogacion (Si -> No), Estado garantia; plazo al final."""
        return (i["segmento"].casefold(), i["linea"].casefold(), i["rango_monto_inferior"], i["rango_score_inferior"],
                0 if i["subrogacion"] == "Sí" else 1, i["estado_garantia"].casefold(), i["rango_plazo_inferior"])

    def test_orden_s015_1_monto_antes_que_score_y_plazo_al_final(self):
        repo = self.newrepo()
        rows = [self.rowof(rango_monto_inferior=100, rango_score_inferior=0), self.rowof(rango_monto_inferior=9, rango_score_inferior=700),
                self.rowof(rango_monto_inferior=9, rango_score_inferior=70), self.rowof(rango_monto_inferior=9, rango_score_inferior=70, rango_plazo_inferior=6),
                self.rowof(rango_monto_inferior=9, rango_score_inferior=70, rango_plazo_inferior=6, subrogacion=False)]
        self.assertTrue(self.load(repo, self.xl(rows)).ok)
        got = [(i["rango_monto_inferior"], i["rango_score_inferior"], i["rango_plazo_inferior"], i["subrogacion"]) for i in self.get(repo)[1]["items"]]
        # el orden del CA4 (Score antes que Monto) daria otro resultado: aqui manda la tabla de ordenamiento
        self.assertEqual(got, [(9, 70, 6, "Sí"), (9, 70, 12, "Sí"), (9, 70, 6, "No"), (9, 700, 12, "Sí"), (100, 0, 12, "Sí")])

    def test_score_y_plazo_enteros_de_0_a_1000(self):
        for ok in (0, 1000, "500", 12.0):
            self.assertTrue(self.load(self.newrepo(), self.xl([self.rowof(rango_score_inferior=ok, rango_plazo_inferior=ok)])).ok, ok)
        for field, label in (("rango_score_inferior", "Rango score inferior"), ("rango_plazo_inferior", "Rango plazo inferior")):
            for bad in (-1, 1001):  # paso 5
                self.assertEqual(self.sp_message([self.rowof(**{field: bad})]), "El campo %s debe estar entre 0 y 1000." % label, (field, bad))
            for bad in (12.5, "abc"):  # paso 4 (tipo)
                self.assertEqual(self.sp_message([self.rowof(**{field: bad})]), self.required_msg(), (field, bad))

    def test_monto_entero_mayor_o_igual_a_0(self):
        self.assertEqual(self.sp_message([self.rowof(rango_monto_inferior=-1)]), "El campo Rango monto inferior debe ser mayor o igual a 0.")
        for bad in (0.5, "abc"):
            self.assertEqual(self.sp_message([self.rowof(rango_monto_inferior=bad)]), self.required_msg(), bad)

    def test_cor_es_tasa_efectiva_anual_decimal_de_0_a_1_con_4_decimales(self):
        """S015-2."""
        repo = self.newrepo()
        rows = [self.rowof(cor_score_ea=0), self.rowof(rango_score_inferior=1, cor_score_ea=1), self.rowof(rango_score_inferior=2, cor_score_ea="12.5%"),
                self.rowof(rango_score_inferior=3, cor_score_ea="0.1234")]
        self.assertTrue(self.load(repo, self.xl(rows)).ok)
        self.assertEqual([x["cor_score_ea"] for x in self.snap(repo)], [Decimal(0), Decimal(1), Decimal("0.125"), Decimal("0.1234")])
        for bad in (-0.01, 1.01, 12.5, "101%"):
            self.assertEqual(self.sp_message([self.rowof(cor_score_ea=bad)]), "El campo CoR Score EA debe estar entre 0% y 100%.", bad)
        self.assertEqual(self.sp_message([self.rowof(cor_score_ea="abc")]), self.required_msg())
        self.assertTrue(self.load(self.newrepo(), self.xl([self.rowof(cor_score_ea=0.12345)])).ok)  # el SP real no documenta limite de decimales

    def test_s015_3_solo_llave_unica_sin_validar_solapamiento_de_rangos(self):
        rows = [self.rowof(rango_score_inferior=100), self.rowof(rango_score_inferior=100 + 1), self.rowof(rango_score_inferior=100 + 2, cor_score_ea=0.9)]
        self.assertTrue(self.load(self.newrepo(), self.xl(rows)).ok)  # rangos «solapados» o con huecos: no se validan

    def test_la_llave_incluye_los_7_campos(self):
        base = self.rowof()
        variantes = [self.rowof(rango_plazo_inferior=6), self.rowof(rango_monto_inferior=1), self.rowof(rango_score_inferior=1),
                     self.rowof(subrogacion=False), self.rowof(estado_garantia="Usada"), self.rowof(linea="LINEA_FICTICIA_2"), self.rowof(segmento="SEG_FICTICIO_B")]
        r = self.load(self.newrepo(), self.xl([base] + variantes))
        self.assertTrue(r.ok, r.errors)
        self.assertEqual(r.loaded, 8)


if __name__ == "__main__":
    unittest.main()
