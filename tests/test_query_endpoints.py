import unittest

import support as s
from api import home_loan_params_controller as handlers
from infrastructure.repositories.in_memory_viv_opex_repository import InMemoryVivOpexRepository


class QueryEndpointsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.repo = InMemoryVivOpexRepository()
        r = s.load(cls.repo, s.fixture("opex_vivienda_valido.xlsx"), user="ana.ficticia")
        assert r.ok, r.errors

    def get(self, **q):
        q.setdefault("paramType", "opex_vivienda")
        return handlers.get_params({"opex_vivienda": self.repo}, {k: str(v) for k, v in q.items()})

    def test_paginacion_10_por_pagina(self):
        st, p1 = self.get(page=1)
        self.assertEqual((st, len(p1["items"]), p1["total"], p1["total_pages"], p1["page_size"]), (200, 10, 36, 4, 10))
        self.assertEqual(len(self.get(page=4)[1]["items"]), 6)
        self.assertEqual(self.get(page=5)[1]["items"], [])

    def test_orden_ascendente_en_todas_las_paginas(self):
        items = [i for p in (1, 2, 3, 4) for i in self.get(page=p)[1]["items"]]
        keys = [(i["segmento"], i["linea"], i["rango_plazo_inferior"], i["rango_monto_inferior"]) for i in items]
        self.assertEqual(keys, sorted(keys))
        self.assertEqual(keys[0], ("SEG_FICTICIO_A", "LINEA_FICTICIA_1", 60, 0))
        self.assertEqual(keys[-1], ("SEG_FICTICIO_C", "LINEA_FICTICIA_2", 180, 50000000))

    def test_orden_numerico_no_alfabetico(self):
        repo = InMemoryVivOpexRepository(plazos={"VIVIENDA": [60, 120]})
        s.load(repo, s.xlsx([s.row(plazo=120, monto=9), s.row(plazo=60, monto=100), s.row(plazo=60, monto=20)]))
        got = [(i["rango_plazo_inferior"], i["rango_monto_inferior"]) for i in repo.get_all({}, 1, 10)[0]]
        self.assertEqual(got, [(60, 20), (60, 100), (120, 9)])

    def test_filtros_por_los_4_campos(self):
        self.assertEqual(self.get(segmento="seg_ficticio_b")[1]["total"], 12)
        self.assertEqual(self.get(linea="fict")[1]["total"], 36)
        self.assertEqual(self.get(rango_plazo_inferior=120)[1]["total"], 12)
        self.assertEqual(self.get(rango_monto_inferior=50000000)[1]["total"], 18)
        st, r = self.get(segmento="SEG_FICTICIO_A", linea="LINEA_FICTICIA_2", rango_plazo_inferior=180, rango_monto_inferior=0)
        self.assertEqual((st, r["total"], len(r["items"])), (200, 1, 1))
        self.assertEqual(self.get(segmento="inexistente")[1]["total"], 0)

    def test_filtro_numerico_invalido_es_400(self):
        self.assertEqual(self.get(rango_plazo_inferior="abc")[0], 400)
        self.assertEqual(self.get(page=0)[0], 400)
        self.assertEqual(self.get(page="x")[0], 400)

    def test_ultimo_cargue_en_la_respuesta(self):
        last = self.get()[1]["ultimo_cargue"]
        self.assertEqual(last["usuario"], "ana.ficticia")

    def test_formato_opex_y_param_type(self):
        self.assertIsInstance(self.get()[1]["items"][0]["opex_ea"], str)
        self.assertEqual(handlers.get_params({"opex_vivienda": self.repo}, {"paramType": "opex"})[0], 400)

    def test_sin_auditoria_y_ultimo_cargue_sale_de_la_tabla(self):
        # la HU VIV_018 no exige auditar el cargue: get-audit no soporta opex_vivienda; CA1 (ultimo cargue) se lee de la tabla
        repo = InMemoryVivOpexRepository()
        self.assertEqual(handlers.get_audit({"opex_vivienda": repo}, {"paramType": "opex_vivienda"})[0], 400)
        self.assertIsNone(handlers.get_params({"opex_vivienda": repo}, {"paramType": "opex_vivienda"})[1]["ultimo_cargue"])
        s.load(repo, s.xlsx([s.row()]), user="u1")
        s.load(repo, s.xlsx([s.row(), s.row()]), user="u2")   # rechazado: no cambia el ultimo cargue
        self.assertEqual(handlers.get_params({"opex_vivienda": repo}, {"paramType": "opex_vivienda"})[1]["ultimo_cargue"]["usuario"], "u1")


if __name__ == "__main__":
    unittest.main()
