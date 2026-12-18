"""HU MPP_002 Evolucion Grid: paginacion, orden y filtro del lado del servidor (S002-1..S002-4)."""
import os
import threading
from dataclasses import dataclass
import unittest
import urllib.request
import json
from unittest import mock

import support as s
import config
from api import opex_home_loan_controller as handlers
from domain.entities.page_request import PageRequest
from infrastructure.repositories.in_memory_opex_home_loan_repository import InMemoryOpexHomeLoanRepository
from infrastructure.repositories.opex_home_loan_repository import OpexHomeLoanRepository
from infrastructure.repositories.parameters_repository import ParametersRepository
import local_runner


class PaginacionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.repo = InMemoryOpexHomeLoanRepository()
        assert s.load(cls.repo, s.fixture("opex_vivienda_valido.xlsx")).ok

    def get(self, **q):
        q.setdefault("paramType", "opex_vivienda")
        return handlers.get_params(self.repo, {k: str(v) for k, v in q.items()})

    def test_constantes_de_los_supuestos(self):
        self.assertEqual(config.PAGE_SIZES, (10, 30, 50))          # criterio 1
        self.assertEqual(config.DEFAULT_PAGE_SIZE, 10)             # S002-1
        self.assertEqual((config.FILTER_DEBOUNCE_MS, config.FILTER_MIN_CHARS), (300, 2))  # S002-2

    def test_tamano_por_defecto_es_10(self):
        st, r = self.get()
        self.assertEqual((st, r["page_size"], len(r["items"]), r["total"], r["page_sizes"]), (200, 10, 10, 36, [10, 30, 50]))

    def test_tamanos_30_y_50(self):
        r30 = self.get(size=30)[1]
        self.assertEqual((len(r30["items"]), r30["total_pages"]), (30, 2))
        self.assertEqual(len(self.get(size=30, page=2)[1]["items"]), 6)
        r50 = self.get(size=50)[1]
        self.assertEqual((len(r50["items"]), r50["total_pages"], r50["total"]), (36, 1, 36))

    def test_tamano_no_permitido_es_400(self):
        for bad in ("25", "0", "abc", "100"):
            self.assertEqual(self.get(size=bad)[0], 400, bad)

    def test_total_y_paginas_siguen_al_filtro(self):
        r = self.get(segmento="SEG_FICTICIO_A", size=10)[1]
        self.assertEqual((r["total"], r["total_pages"], len(r["items"])), (12, 2, 10))
        self.assertEqual(len(self.get(segmento="SEG_FICTICIO_A", page=2)[1]["items"]), 2)

    def test_orden_por_cada_columna_en_ambos_sentidos(self):
        for field in ("segmento", "linea", "rango_plazo_inferior", "rango_monto_inferior", "opex_ea"):
            for d in ("asc", "desc"):
                allrows = [i for p in (1, 2) for i in self.get(sort=field, dir=d, size=30, page=p)[1]["items"]]
                self.assertEqual(len(allrows), 36)
                vals = [float(i[field]) if field == "opex_ea" else i[field] for i in allrows]
                if isinstance(vals[0], str):
                    vals = [v.casefold() for v in vals]
                self.assertEqual(vals, sorted(vals, reverse=(d == "desc")), (field, d))

    def test_orden_se_respeta_entre_paginas(self):
        p = [i for n in (1, 2, 3, 4) for i in self.get(sort="rango_monto_inferior", dir="desc", page=n)[1]["items"]]
        montos = [i["rango_monto_inferior"] for i in p]
        self.assertEqual(montos, sorted(montos, reverse=True))
        self.assertEqual(len({(i["segmento"], i["linea"], i["rango_plazo_inferior"], i["rango_monto_inferior"]) for i in p}), 36)

    def test_sort_invalido_o_inyeccion_es_400(self):
        for bad in ("nada", "segmento; DROP TABLE x", "segmento desc"):
            self.assertEqual(self.get(sort=bad)[0], 400, bad)
        self.assertEqual(self.get(dir="sideways")[0], 400)

    def test_orden_por_defecto_sin_sort_es_el_de_la_hu(self):
        r = self.get()[1]
        self.assertEqual((r["sort"], r["dir"]), ("segmento", "asc"))
        self.assertEqual(r["items"][0]["segmento"], "SEG_FICTICIO_A")

    def test_filtro_minimo_de_caracteres_interruptor(self):
        self.assertEqual(self.get(segmento="S")[0], 200)  # apagado por defecto: el servidor acepta 1 caracter
        with mock.patch.dict(os.environ, {"ENFORCE_FILTER_MIN_CHARS_SERVER": "1"}):
            self.assertEqual(self.get(segmento="S")[0], 400)
            self.assertEqual(self.get(segmento="SE")[0], 200)

    def test_pagina_fuera_de_rango_devuelve_vacia_con_total(self):
        r = self.get(page=99)[1]
        self.assertEqual((r["items"], r["total"]), ([], 36))

    def test_auditoria_acepta_size(self):
        repo = InMemoryOpexHomeLoanRepository()
        for _ in range(12):
            s.load(repo, s.xlsx([s.row()]))
        st, a = handlers.get_audit(repo, {"paramType": "opex_vivienda", "size": "30"})
        self.assertEqual((st, len(a["items"]), a["total"], a["page_size"]), (200, 12, 12, 30))


class GrillaAnidadaTest(unittest.TestCase):
    """S002-4: la grilla anidada usa exactamente la misma logica (ParametersRepository.page_in_memory / get_page). Datos ficticios."""
    @dataclass
    class Hijo:
        id: int
        nombre: str

    def repo(self):
        return ParametersRepository(source="ADMMPP_PR.VW_HIJO_FICTICIO", entity=self.Hijo,
                                    columns=(("NUM_ID", "id"), ("STR_NOMBRE", "nombre")), default_order=("id",))

    def rows(self):
        return [self.Hijo(i, "HIJO_%02d" % i) for i in range(1, 36)]

    def test_mismo_comportamiento_que_la_principal(self):
        items, total = self.repo().page_in_memory(self.rows(), {}, PageRequest(2, 30, "nombre", "desc"))
        self.assertEqual((total, len(items)), (35, 5))
        self.assertEqual(items[0].nombre, "HIJO_05")

    def test_filtro_y_orden_por_defecto(self):
        items, total = self.repo().page_in_memory(self.rows(), {"nombre": "hijo_1"}, PageRequest(1, 10, "id", "asc"))
        self.assertEqual((total, [i.id for i in items]), (10, list(range(10, 20))))

    def test_sort_fuera_de_la_lista_blanca(self):
        from domain.exceptions import InvalidRequest
        with self.assertRaises(InvalidRequest):
            self.repo().page_in_memory(self.rows(), {}, PageRequest(1, 10, "x; DROP TABLE y", "asc"))


class SqlGeneradoTest(unittest.TestCase):
    """El adaptador SQL no se puede ejecutar aqui: se verifica el texto SQL que genera con una conexion falsa."""
    def test_offset_fetch_orden_y_filtro_parametrizados(self):
        calls = []

        class Cur:
            def execute(self, sql, params=()):
                calls.append((sql, list(params)))
                return self

            def fetchall(self):
                return [(0,)] if "COUNT" in calls[-1][0] else []

        class Cn:
            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

            def cursor(self):
                return Cur()

        repo = OpexHomeLoanRepository(connect=lambda: Cn())
        req = PageRequest(3, 30, "rango_monto_inferior", "desc")
        repo.get_all({"segmento": "ab%", "linea": None}, req)
        count_sql, count_params = calls[0]
        page_sql, page_params = calls[1]
        self.assertIn("COUNT(*)", count_sql)
        self.assertIn("FROM ADMMPP_PR.VW_VIV_TASAS_OPEX", page_sql)
        self.assertNotIn("TOP", page_sql)  # la vista no limita filas
        self.assertIn("STR_SEGMENTO LIKE ? ESCAPE", page_sql)
        self.assertIn("ORDER BY NUM_RANGO_MONTO_INFERIOR DESC, STR_SEGMENTO ASC, STR_LINEA ASC, NUM_RANGO_PLAZO_INFERIOR ASC", page_sql)
        self.assertIn("OFFSET ? ROWS FETCH NEXT ? ROWS ONLY", page_sql)
        self.assertEqual(page_params[-2:], [60, 30])
        self.assertEqual(page_params[0], "%ab\\%%")  # el comodin del usuario se escapa; el valor va como parametro


class HttpPaginacionTest(unittest.TestCase):
    def test_size_sort_dir_por_http(self):
        repo = InMemoryOpexHomeLoanRepository()
        s.load(repo, s.fixture("opex_vivienda_valido.xlsx"))
        srv = local_runner.serve(repo, port=0)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            url = "http://127.0.0.1:%d/api/get-params?paramType=opex_vivienda&size=30&sort=opex_ea&dir=desc&page=2" % srv.server_address[1]
            with urllib.request.urlopen(url) as resp:
                d = json.loads(resp.read())
            self.assertEqual((d["page"], d["page_size"], len(d["items"]), d["total"], d["sort"], d["dir"]), (2, 30, 6, 36, "opex_ea", "desc"))
        finally:
            srv.shutdown()
            srv.server_close()


if __name__ == "__main__":
    unittest.main()
