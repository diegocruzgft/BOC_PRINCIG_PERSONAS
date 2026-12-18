"""HU TO_115: Segmento especial (tabla administrable): sin Id en la grilla, orden por Descripcion ASC y filtro al escribir."""
import json
import threading
import unittest
import urllib.request

import support  # noqa: F401  (rutas del backend)
import config
import dependencies
from api import opex_home_loan_controller as handlers
from domain.entities.page_request import PageRequest
from domain.entities.parameters_administration.special_segment import SpecialSegment
from infrastructure.repositories.generic_crud_parameters_repository import GenericCrudParametersRepository
import local_runner

PT, CAT = config.SPECIAL_SEGMENTS_PARAM_TYPE, config.SPECIAL_SEGMENTS_CATALOG_TYPE


class SegmentoEspecialTest(unittest.TestCase):
    def setUp(self):
        self.repo = dependencies.build_repositories()[PT]
        self.repos = {PT: self.repo, CAT: self.repo}

    def get(self, **q):
        return handlers.get_params(self.repos, dict({"paramType": PT}, **{k: str(v) for k, v in q.items()}))

    def test_orden_alfabetico_ascendente_por_descripcion_por_defecto(self):
        st, r = self.get()
        self.assertEqual((st, r["sort"], r["dir"], r["total"]), (200, "descripcion", "asc", 8))
        self.assertEqual([i["descripcion"] for i in r["items"]], [
            "Álamo ficticio", "alfa ficticio", "Beta ficticio", "delta ficticio", "Épsilon ficticio", "Gamma ficticio",
            "segmento beta 2 (ficticio)", "Segmento Zeta (ficticio)"])

    def test_el_orden_ignora_mayusculas_y_tildes(self):
        names = [i["descripcion"] for i in self.get()[1]["items"]]
        self.assertEqual(names[0:2], ["Álamo ficticio", "alfa ficticio"])  # 'Álamo' (A mayuscula con tilde) antes de 'alfa': l-a < l-f
        self.assertLess(names.index("delta ficticio"), names.index("Épsilon ficticio"))
        self.assertLess(names.index("segmento beta 2 (ficticio)"), names.index("Segmento Zeta (ficticio)"))

    def test_el_id_no_se_muestra_pero_sigue_disponible(self):
        r = self.get()[1]
        self.assertEqual(r["hidden_fields"], ["id"])           # la grilla oculta el campo
        self.assertIn("id", r["items"][0])                     # edicion y listas lo siguen necesitando

    def test_filtro_sobre_descripcion(self):
        r = self.get(descripcion="BETA")[1]
        self.assertEqual(r["total"], 2)
        self.assertEqual([i["descripcion"] for i in r["items"]], ["Beta ficticio", "segmento beta 2 (ficticio)"])
        self.assertEqual(self.get(descripcion="inexistente")[1]["total"], 0)
        self.assertEqual(self.get(descripcion="  ")[1]["total"], 8)  # vacio = sin filtro

    def test_filtro_y_paginacion_mpp002(self):
        for i in range(30):
            self.repo.add(SpecialSegment("Relleno %02d" % i))
        r = self.get(size=30)[1]
        self.assertEqual((r["total"], len(r["items"]), r["total_pages"]), (38, 30, 2))
        self.assertEqual(self.get(descripcion="relleno", size=10, page=3)[1]["items"][0]["descripcion"], "Relleno 20")
        self.assertEqual(self.get(size=25)[0], 400)

    def test_orden_descendente_si_se_pide(self):
        r = self.get(dir="desc")[1]
        self.assertEqual(r["items"][0]["descripcion"], "Segmento Zeta (ficticio)")

    def test_listas_ordenadas_por_descripcion_ascendente(self):
        st, r = handlers.get_params(self.repos, {"paramType": CAT})
        names = [i["descripcion"] for i in r["items"]]
        self.assertEqual((st, r["total"], names[0], names[-1]), (200, 8, "Álamo ficticio", "Segmento Zeta (ficticio)"))
        self.assertEqual(names, [i["descripcion"] for i in self.get(size=10)[1]["items"]])

    def test_sin_datos(self):
        repo = dependencies.build_repositories()[PT]
        repo._seed = []
        repo.reset()
        st, r = handlers.get_params({PT: repo}, {"paramType": PT})
        self.assertEqual((st, r["items"], r["total"]), (200, [], 0))

    def test_sql_generado(self):
        calls = []

        class Cur:
            def execute(self, sql, params=()):
                calls.append((sql, list(params)))
                return self
            def fetchall(self):
                return [(0,)] if "COUNT" in calls[-1][0] else []

        class Cn:
            def __enter__(self): return self
            def __exit__(self, *a): return False
            def cursor(self): return Cur()

        repo = GenericCrudParametersRepository(source=config.SPECIAL_SEGMENTS_VIEW, entity=SpecialSegment,
                                               columns=config.SPECIAL_SEGMENTS_COLUMNS, default_order=config.SPECIAL_SEGMENTS_ORDER,
                                               connect=lambda: Cn())
        repo.get_page({"descripcion": "beta"}, PageRequest(1, 10, "descripcion", "asc"))
        self.assertIn("FROM ADMMPP_PR.VW_ITEMS_SEGMENTOS_ESPECIALES WHERE STR_DESCRIPCION LIKE ?", calls[1][0])
        self.assertIn("ORDER BY STR_DESCRIPCION ASC, NUM_ID_SEGMENTO_ESPECIAL ASC OFFSET ? ROWS FETCH NEXT ? ROWS ONLY", calls[1][0])
        self.assertNotIn("TOP", calls[1][0])  # la vista no limita filas
        repo.get_list()
        self.assertIn("ORDER BY STR_DESCRIPCION ASC, NUM_ID_SEGMENTO_ESPECIAL ASC", calls[2][0])


class HttpSegmentoEspecialTest(unittest.TestCase):
    def test_http(self):
        srv = local_runner.serve(port=0)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            url = "http://127.0.0.1:%d/api/get-params?paramType=%s&descripcion=beta" % (srv.server_address[1], PT)
            with urllib.request.urlopen(url) as resp:
                d = json.loads(resp.read())
            self.assertEqual((d["total"], d["hidden_fields"]), (2, ["id"]))
        finally:
            srv.shutdown()
            srv.server_close()


if __name__ == "__main__":
    unittest.main()
