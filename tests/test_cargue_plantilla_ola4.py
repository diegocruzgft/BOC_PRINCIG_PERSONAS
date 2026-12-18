"""Ajuste de TO_114 y TO_116 a la plantilla de cargue Excel (SF-216): entidad validada en __init__, repositorio con bulk_upsert y
get_columns_excel (TBL_CONF_GRID), caso de uso con el orden de la plantilla. Sin SQL Server: el repositorio SQL se prueba con una
conexion simulada que guarda las llamadas."""
import json
import unittest
from datetime import datetime
from unittest import mock

import support_ola4 as s
from application.use_cases.load_commercial_plant_use_case import LoadCommercialPlantUseCase
from application.use_cases.load_special_segments_use_case import LoadSpecialSegmentsUseCase
from domain.entities.parameters_administration.planta_comercial import PlantaComercial
from domain.entities.parameters_administration.sp_load_result import SpLoadResult
from domain.entities.parameters_administration.tasas_seg_especiales import TasasSegEspeciales
from domain.exceptions import RepositoryError
from infrastructure.repositories.commercial_plant_repository import CommercialPlantRepository
from infrastructure.repositories.specialSegments_repository import SpecialSegmentsRepository
from utils.errors import AppError

NOW = datetime(2026, 12, 18, 10, 30, 5)
CASE = {s.config.SPECIAL_SEGMENTS: s.config.SPECIAL_SEGMENTS_NAME, s.config.COMMERCIAL_PLANT: s.config.COMMERCIAL_PLANT_NAME}
SSE = dict(segmento_especial="SE1", segmento="SG1", destino="D1", seguro_cuota_protegida="SI", seguro_vive_la_vida="NO",
           tasa_especial_mv=0.9, fecha_vigencia="2026-12-01", estado="ACTIVO", user="ana")


class FakeCursor:
    def __init__(self, conn):
        self.conn = conn

    def execute(self, sql, params=()):
        self.conn.calls.append((sql, list(params)))
        self.conn.last = sql
        return self

    def fetchone(self):
        return self.conn.sp_rows.pop(0)

    def fetchall(self):
        return self.conn.fetch_rows


class FakeConn:
    """Conexion simulada: guarda (sql, parametros); sp_rows = filas que devuelve el SP, fetch_rows = respuesta de los SELECT."""
    def __init__(self, sp_rows=None, fetch_rows=None):
        self.calls, self.sp_rows, self.fetch_rows = [], list(sp_rows or []), fetch_rows if fetch_rows is not None else [(0,)]

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def cursor(self):
        return FakeCursor(self)


def repo_with(cls, conn):
    return cls(connect=lambda: conn)


def ok_row(n=1):
    return (1, None, n, 0, n)


class TasasSegEspecialesEntityTest(unittest.TestCase):
    def test_to_dict_lleva_cada_dato_en_su_propiedad(self):
        with mock.patch("domain.entities.parameters_administration.tasas_seg_especiales.get_current_date", return_value=NOW):
            e = TasasSegEspeciales(**dict(SSE, tasa_especial_mv="2,25%"))
        self.assertEqual(e.to_dict(), {
            "SegmentoEspecial": "SE1", "Segmento": "SG1", "Destino": "D1", "SeguroCuotaProtegida": "SI", "SeguroViveLaVida": "NO",
            "TasaEspecialMv": 2.25, "FechaVigencia": "2026-12-01", "Estado": "ACTIVO", "UserName": "ana",
            "ProcessedDate": "2026-12-18 10:30:05"})
        self.assertTrue(repr(e).startswith("TasasSegEspeciales(segmento_especial='SE1'"))
        self.assertIn("tasa_especial_mv=2.25", repr(e))

    def test_obligatorios_cada_uno_con_su_mensaje_y_campo(self):
        for field in ("segmento_especial", "segmento", "destino", "seguro_cuota_protegida", "seguro_vive_la_vida", "fecha_vigencia", "estado", "user"):
            for empty in (None, "", "   "):
                with self.assertRaises(AppError) as ctx:
                    TasasSegEspeciales(**dict(SSE, **{field: empty}))
                self.assertEqual((ctx.exception.code, ctx.exception.message, ctx.exception.details["field"]),
                                 ("VALIDATION_ERROR", f"El campo '{field}' es obligatorio.", field))

    def test_tasa_numero_mayor_o_igual_a_cero(self):
        self.assertEqual(TasasSegEspeciales(**dict(SSE, tasa_especial_mv=0)).tasa_especial_mv, 0.0)
        for bad in (-0.01, "abc", None, float("nan"), float("inf"), ""):
            with self.assertRaises(AppError) as ctx:
                TasasSegEspeciales(**dict(SSE, tasa_especial_mv=bad))
            self.assertEqual((ctx.exception.message, ctx.exception.details["field"]),
                             ("El campo 'tasa_especial_mv' debe ser un número mayor o igual a cero.", "tasa_especial_mv"))

    def test_error_inesperado_es_internal_error(self):
        with mock.patch("domain.entities.parameters_administration.tasas_seg_especiales.get_current_date", side_effect=RuntimeError("x")):
            with self.assertRaises(AppError) as ctx:
                TasasSegEspeciales(**SSE)
        self.assertEqual(ctx.exception.code, "INTERNAL_ERROR")


class PlantaComercialEntityTest(unittest.TestCase):
    def test_to_dict_lleva_cada_dato_en_su_propiedad(self):
        with mock.patch("domain.entities.parameters_administration.planta_comercial.get_current_date", return_value=NOW):
            e = PlantaComercial(codigo=" COM001 ", usuario_comercial_originador="usr.a", zona_comercial="ZONA_N", user="ana")
        self.assertEqual(e.to_dict(), {"Codigo": "COM001", "UsuarioComercialOriginador": "usr.a", "ZonaComercial": "ZONA_N",
                                       "UserName": "ana", "ProcessedDate": "2026-12-18 10:30:05"})
        self.assertEqual(repr(e), "PlantaComercial(codigo='COM001', usuario_comercial_originador='usr.a', zona_comercial='ZONA_N', "
                                  "user='ana', processed_date='2026-12-18 10:30:05')")

    def test_obligatorios_cada_uno_con_su_mensaje_y_campo(self):
        base = dict(codigo="C", usuario_comercial_originador="u", zona_comercial="z", user="ana")
        for field in base:
            with self.assertRaises(AppError) as ctx:
                PlantaComercial(**dict(base, **{field: None}))
            self.assertEqual((ctx.exception.code, ctx.exception.message, ctx.exception.details),
                             ("VALIDATION_ERROR", f"El campo '{field}' es obligatorio.", {"field": field, "received": None}))

    def test_codigo_duplicado_no_se_valida_en_la_entidad(self):
        PlantaComercial("COM001", "u", "z", "ana")
        PlantaComercial("com 001", "u", "z", "ana")


class RepositoryTest(unittest.TestCase):
    def check_bulk(self, cls, proc, view_count_rows):
        conn = FakeConn(sp_rows=[ok_row(2)], fetch_rows=[(view_count_rows,)])
        res = repo_with(cls, conn).bulk_upsert([{"a": 1}, {"a": 2}])
        self.assertEqual((res.ok, res.insertados, res.actualizados, res.afectados, res.registros_anteriores), (True, 2, 0, 2, view_count_rows))
        sql, params = conn.calls[-1]
        self.assertEqual(sql, "EXEC %s @items_json=?, @truncate=?" % proc)
        self.assertEqual(json.loads(params[0]), [{"a": 1}, {"a": 2}])
        self.assertEqual(params[1], 1)

    def test_bulk_upsert_llama_el_sp_con_items_json_y_truncate(self):
        self.check_bulk(SpecialSegmentsRepository, "ADMMPP_PR.SP_MERGE_TASAS_SEG_ESPECIALES", 3)
        self.check_bulk(CommercialPlantRepository, "ADMMPP_PR.SP_MERGE_PLANTA_COMERCIAL", 0)

    def test_bulk_upsert_pasa_los_parametros_de_la_plantilla(self):
        for cls, proc in ((SpecialSegmentsRepository, "ADMMPP_PR.SP_MERGE_TASAS_SEG_ESPECIALES"),
                          (CommercialPlantRepository, "ADMMPP_PR.SP_MERGE_PLANTA_COMERCIAL")):
            repo = repo_with(cls, FakeConn(fetch_rows=[(0,)]))
            with mock.patch.object(cls, "bulk_execute_sp", return_value=SpLoadResult(True, None, 1, 0, 1)) as m:
                repo.bulk_upsert([{"a": 1}])
            m.assert_called_once_with(procedure_name=proc, items=[{"a": 1}], batch_size=500, parameter_name="items_json",
                                      max_payload_bytes=5_000_000, min_batch_size=50, extra_params={"truncate": 1})

    def test_bulk_upsert_devuelve_el_mensaje_del_sp_si_ok_es_cero(self):
        conn = FakeConn(sp_rows=[(0, "El archivo contiene códigos comerciales duplicados.", None, None, None)])
        res = repo_with(CommercialPlantRepository, conn).bulk_upsert([{"a": 1}])
        self.assertEqual((res.ok, res.message), (False, "El archivo contiene códigos comerciales duplicados."))

    def test_bulk_upsert_error_de_base_es_repository_error(self):
        def boom():
            raise OSError("sin conexion")
        with self.assertRaises(RepositoryError):
            CommercialPlantRepository(connect=boom).bulk_upsert([{"a": 1}])

    def test_lotes_de_500_truncate_solo_en_el_primero_y_se_detiene_en_el_primer_error(self):
        conn = FakeConn(sp_rows=[ok_row(500), ok_row(500), ok_row(100)])
        res = repo_with(CommercialPlantRepository, conn).bulk_execute_sp(
            "ADMMPP_PR.SP_MERGE_PLANTA_COMERCIAL", [{"i": i} for i in range(1100)], 500, "items_json", 5_000_000, 50, {"truncate": 1})
        self.assertEqual((res.ok, res.insertados), (True, 1100))
        self.assertEqual([len(json.loads(p[0])) for _, p in conn.calls], [500, 500, 100])
        self.assertEqual([p[1] for _, p in conn.calls], [1, 0, 0])
        conn = FakeConn(sp_rows=[ok_row(500), (0, "falla", None, None, None), ok_row(1)])
        res = repo_with(CommercialPlantRepository, conn).bulk_execute_sp(
            "ADMMPP_PR.SP_MERGE_PLANTA_COMERCIAL", [{"i": i} for i in range(1100)], 500, "items_json", 5_000_000, 50, {"truncate": 1})
        self.assertEqual((res.ok, res.message, len(conn.calls)), (False, "falla", 2))

    def test_lote_que_pasa_del_maximo_se_reduce_hasta_el_minimo_y_luego_falla(self):
        items = [{"t": "x" * 100} for _ in range(200)]
        conn = FakeConn(sp_rows=[ok_row(1)] * 20)
        repo_with(CommercialPlantRepository, conn).bulk_execute_sp("ADMMPP_PR.SP", items, 200, "items_json", 8_000, 50, {"truncate": 1})
        sizes = [len(json.loads(p[0])) for _, p in conn.calls]
        self.assertEqual(sum(sizes), 200)
        self.assertTrue(all(50 <= n < 200 for n in sizes[:-1]), sizes)
        with self.assertRaises(RepositoryError):
            repo_with(CommercialPlantRepository, FakeConn()).bulk_execute_sp("ADMMPP_PR.SP", items, 200, "items_json", 1_000, 50, {"truncate": 1})

    def test_nombre_de_procedimiento_no_valido(self):
        with self.assertRaises(RepositoryError):
            repo_with(CommercialPlantRepository, FakeConn()).bulk_execute_sp("ADMMPP_PR.SP; DROP TABLE x", [], 500, "items_json", 1, 1)

    def test_get_columns_excel(self):
        cols = '["A","B"]'
        conn = FakeConn(fetch_rows=[(cols,)])
        repo = repo_with(CommercialPlantRepository, conn)
        self.assertEqual(repo.get_columns_excel(" planta_comercial "), ["A", "B"])
        sql, params = conn.calls[-1]
        self.assertIn("ADMMPP.TBL_CONF_GRID", sql)
        self.assertEqual(params, ["PLANTA_COMERCIAL"])
        for rows, text in (([], "No existe configuración"), ([(None,)], "no tiene COLUMNS_EXCEL"), ([("no json",)], "JSON válido"),
                           ([('{"a":1}',)], "array JSON"), ([('["", 3]',)], "columnas válidas")):
            with self.assertRaisesRegex(ValueError, text):
                repo_with(CommercialPlantRepository, FakeConn(fetch_rows=rows)).get_columns_excel("x")
        with self.assertRaises(ValueError):
            repo.get_columns_excel("  ")
        self.assertEqual(repo_with(CommercialPlantRepository, FakeConn(fetch_rows=[('["A","B","A"," "]',)])).get_columns_excel("x"), ["A", "B"])

    def test_dobles_en_memoria_exponen_los_mismos_metodos(self):
        repos = s.make_repos()
        for key, grid in ((s.config.SPECIAL_SEGMENTS, s.config.GRID_ID_SPECIAL_SEGMENTS), (s.config.COMMERCIAL_PLANT, s.config.GRID_ID_COMMERCIAL_PLANT)):
            self.assertEqual(repos[key].get_columns_excel(grid), s.config.CONFIG_JSON_SPECIAL_SEGMENTS["VALID_COLUMNS"]
                             if key == s.config.SPECIAL_SEGMENTS else s.config.CONFIG_JSON_COMMERCIAL_PLANT["VALID_COLUMNS"])
            with self.assertRaises(ValueError):
                repos[key].get_columns_excel("otro")


class SpyRepo:
    """Repositorio en memoria que guarda lo que recibe bulk_upsert y cuantas veces se consultaron las columnas."""
    def __init__(self, inner, grid):
        self.inner, self.grid, self.upserts, self.grids = inner, grid, [], []

    def get_columns_excel(self, str_id):
        self.grids.append(str_id)
        return self.inner.get_columns_excel(str_id)

    def bulk_upsert(self, items, batch_size=500):
        self.upserts.append(items)
        return self.inner.bulk_upsert(items, batch_size)


class UseCaseTest(unittest.TestCase):
    def setUp(self):
        self.repos = s.make_repos()
        self.control = self.repos["file_load_control"]

    def case(self, pt, uc, rows, header, raw=None):
        """-> (repositorio espia, LoadResult). Un rechazo sube como AppError (como en la plantilla)."""
        spy = self.spy = SpyRepo(self.repos[pt], pt)
        return spy, uc(spy, self.control).execute(raw if raw is not None else s.xlsx(rows, header), "ana", CASE[pt], file_name="t.xlsx")

    def rejected(self, pt, uc, rows, header, raw=None):
        """-> (repositorio espia, AppError que lanzo el caso de uso)."""
        with self.assertRaises(AppError) as ctx:
            self.case(pt, uc, rows, header, raw)
        return self.spy, ctx.exception

    def test_to114_columnas_de_tbl_conf_grid_y_bulk_upsert_con_to_dict(self):
        spy, r = self.case(s.config.SPECIAL_SEGMENTS, LoadSpecialSegmentsUseCase, [s.sse_row(tasa="2,5%"), s.sse_row(d="DESTINO_FICTICIO_2")], s.SSE_COLS)
        self.assertTrue(r.ok, r.errors)
        self.assertEqual(spy.grids, ["tasas_seg_especiales"])
        self.assertEqual(len(spy.upserts), 1)
        first = spy.upserts[0][0]
        self.assertEqual(sorted(first), sorted(["SegmentoEspecial", "Segmento", "Destino", "SeguroCuotaProtegida", "SeguroViveLaVida",
                                                "TasaEspecialMv", "FechaVigencia", "Estado", "UserName", "ProcessedDate"]))
        self.assertEqual((first["TasaEspecialMv"], first["Destino"], first["UserName"]), (2.5, "DESTINO_FICTICIO_1", "ana"))
        self.assertEqual(spy.upserts[0][1]["Destino"], "DESTINO_FICTICIO_2")

    def test_to116_columnas_de_tbl_conf_grid_y_bulk_upsert_con_to_dict(self):
        spy, r = self.case(s.config.COMMERCIAL_PLANT, LoadCommercialPlantUseCase, [s.pc_row(1001), s.pc_row("COM002", "u2", "Z2")], s.PC_COLS)
        self.assertTrue(r.ok, r.errors)
        self.assertEqual(spy.grids, ["planta_comercial"])
        self.assertEqual([(i["Codigo"], i["UsuarioComercialOriginador"], i["ZonaComercial"], i["UserName"]) for i in spy.upserts[0]],
                         [("1001", "usuario.ficticio1", "ZONA_NORTE", "ana"), ("COM002", "u2", "Z2", "ana")])

    def test_columnas_vienen_de_la_configuracion_no_del_codigo(self):
        inner = self.repos[s.config.COMMERCIAL_PLANT]
        spy = SpyRepo(inner, "x")
        spy.get_columns_excel = lambda str_id: ["COD", "USR", "ZONA"]
        r = LoadCommercialPlantUseCase(spy, self.control).execute(s.xlsx([["A1", "u", "z"]], ["COD", "USR", "ZONA"]), "ana", "Planta comercial")
        self.assertTrue(r.ok, r.errors)
        self.assertEqual(spy.upserts[0][0]["Codigo"], "A1")

    def test_error_de_fila_lanza_app_error_con_el_numero_de_fila_y_corta_en_el_primero(self):
        _, e = self.rejected(s.config.SPECIAL_SEGMENTS, LoadSpecialSegmentsUseCase,
                             [s.sse_row(), s.sse_row(), s.sse_row(estado=None), s.sse_row(tasa="abc")], s.SSE_COLS)
        self.assertEqual((e.code, e.message), ("VALIDATION_ERROR", "Error en la fila 4: El campo 'estado' es obligatorio."))
        self.assertEqual((e.details["fila_excel"], e.details["case_name"], e.details["columna"]), (4, "Tasas segmentos especiales", "ESTADO"))
        _, e = self.rejected(s.config.COMMERCIAL_PLANT, LoadCommercialPlantUseCase, [s.pc_row(), s.pc_row(zona=None)], s.PC_COLS)
        self.assertEqual(e.message, "Error en la fila 3: El campo 'zona_comercial' es obligatorio.")
        self.assertEqual((e.details["fila_excel"], e.details["case_name"]), (3, "Planta comercial personas"))

    def test_fila_vacia_en_medio_no_corre_el_numero_de_fila(self):
        rows = [s.sse_row(), [None] * 8, s.sse_row(estado=None)]
        _, e = self.rejected(s.config.SPECIAL_SEGMENTS, LoadSpecialSegmentsUseCase, rows, s.SSE_COLS)
        self.assertEqual(e.details["fila_excel"], 4)

    def test_fila_con_error_no_llama_bulk_upsert_y_audita_rechazado(self):
        spy, e = self.rejected(s.config.COMMERCIAL_PLANT, LoadCommercialPlantUseCase, [s.pc_row(usuario=None)], s.PC_COLS)
        self.assertEqual(spy.upserts, [])
        last = self.control.get_loads(s.config.COMMERCIAL_PLANT)[-1]
        self.assertEqual((last.resultado, last.nombre_archivo, last.detalle), ("RECHAZADO", "t.xlsx", e.message))

    def test_columnas_faltantes_lanzan_validation_error(self):
        for pt, uc, row, cols in ((s.config.SPECIAL_SEGMENTS, LoadSpecialSegmentsUseCase, s.sse_row()[:7], s.SSE_COLS[:7]),
                                  (s.config.COMMERCIAL_PLANT, LoadCommercialPlantUseCase, s.pc_row()[:2], s.PC_COLS[:2])):
            spy, e = self.rejected(pt, uc, [row], cols)
            self.assertEqual(e.code, "VALIDATION_ERROR")
            self.assertIn("Faltan columnas obligatorias", e.message)
            self.assertEqual(spy.upserts, [])

    def test_columnas_duplicadas_lanzan_validation_error(self):
        _, e = self.rejected(s.config.COMMERCIAL_PLANT, LoadCommercialPlantUseCase, [s.pc_row() + ["x"]], s.PC_COLS + ["ZONA COMERCIAL"])
        self.assertEqual(e.code, "VALIDATION_ERROR")
        self.assertIn("duplicadas", e.message)
        _, e = self.rejected(s.config.SPECIAL_SEGMENTS, LoadSpecialSegmentsUseCase, [s.sse_row() + ["x"]], s.SSE_COLS + ["ESTADO"])
        self.assertEqual(e.code, "VALIDATION_ERROR")

    def test_archivo_ilegible_es_parse_error_y_sin_registros_es_validation_error(self):
        _, e = self.rejected(s.config.SPECIAL_SEGMENTS, LoadSpecialSegmentsUseCase, None, None, raw=b"no es un excel")
        self.assertEqual((e.code, e.message), ("PARSE_ERROR", "No fue posible leer el archivo Excel."))
        _, e = self.rejected(s.config.COMMERCIAL_PLANT, LoadCommercialPlantUseCase, [], s.PC_COLS)
        self.assertEqual((e.code, e.message), ("VALIDATION_ERROR", "El archivo no tiene registros."))

    def test_ok_cero_del_sp_lanza_app_error_con_su_mensaje(self):
        spy, e = self.rejected(s.config.SPECIAL_SEGMENTS, LoadSpecialSegmentsUseCase, [s.sse_row(d="NO_EXISTE")], s.SSE_COLS)
        self.assertEqual((e.code, e.message), ("VALIDATION_ERROR", "Los siguientes destinos no se encuentran parametrizados: NO_EXISTE"))
        self.assertEqual(len(spy.upserts), 1)
        self.assertEqual(self.control.get_loads(s.config.SPECIAL_SEGMENTS)[-1].resultado, "RECHAZADO")

    def test_to116_duplicado_conserva_el_mensaje_del_sp(self):
        _, e = self.rejected(s.config.COMMERCIAL_PLANT, LoadCommercialPlantUseCase, [s.pc_row("A"), s.pc_row(" a ")], s.PC_COLS)
        self.assertEqual((e.code, e.message), ("LLAVE_DUPLICADA", "El archivo contiene códigos comerciales duplicados."))

    def test_error_de_base_es_db_write_error_y_audita_rechazado(self):
        self.repos[s.config.SPECIAL_SEGMENTS].fail_on_replace = True
        _, e = self.rejected(s.config.SPECIAL_SEGMENTS, LoadSpecialSegmentsUseCase, [s.sse_row()], s.SSE_COLS)
        self.assertEqual((e.code, e.message), ("DB_WRITE_ERROR", "Error durante la escritura en base de datos."))
        self.assertEqual(self.control.get_loads(s.config.SPECIAL_SEGMENTS)[-1].resultado, "RECHAZADO")

    def test_auditoria_exitoso_con_los_conteos(self):
        for pt, uc, rows, cols in ((s.config.SPECIAL_SEGMENTS, LoadSpecialSegmentsUseCase, [s.sse_row(), s.sse_row(d="DESTINO_FICTICIO_2")], s.SSE_COLS),
                                   (s.config.COMMERCIAL_PLANT, LoadCommercialPlantUseCase, [s.pc_row(), s.pc_row("COM2")], s.PC_COLS)):
            _, r = self.case(pt, uc, rows, cols)
            self.assertEqual((r.ok, r.loaded, r.replaced), (True, 2, 0))
            last = self.control.get_loads(pt)[-1]
            self.assertEqual((last.resultado, last.usuario, last.nombre_archivo, last.registros_nuevos, last.registros_anteriores),
                             ("EXITOSO", "ana", "t.xlsx", 2, 0))

    def test_config_error_si_el_repositorio_no_tiene_bulk_upsert(self):
        for uc in (LoadSpecialSegmentsUseCase, LoadCommercialPlantUseCase):
            with self.assertRaises(AppError) as ctx:
                uc(object(), self.control).execute(b"x", "ana", "caso")
            self.assertEqual(ctx.exception.code, "CONFIG_ERROR")

    def test_bad_request_sin_archivo_usuario_o_nombre(self):
        for uc, pt in ((LoadSpecialSegmentsUseCase, s.config.SPECIAL_SEGMENTS), (LoadCommercialPlantUseCase, s.config.COMMERCIAL_PLANT)):
            for args in ((b"", "ana", "caso"), (b"x", "", "caso"), (b"x", "ana", "")):
                with self.assertRaises(AppError) as ctx:
                    uc(self.repos[pt], self.control).execute(*args)
                self.assertEqual(ctx.exception.code, "BAD_REQUEST")

    def test_config_error_si_tbl_conf_grid_falla_o_no_tiene_las_columnas_esperadas(self):
        class NoGrid(SpyRepo):
            def get_columns_excel(self, str_id):
                raise ValueError("No existe configuración de columnas Excel para 'X'.")
        with self.assertRaises(AppError) as ctx:
            LoadCommercialPlantUseCase(NoGrid(self.repos[s.config.COMMERCIAL_PLANT], "x"), self.control).execute(b"x", "ana", "Planta comercial personas")
        self.assertEqual((ctx.exception.code, ctx.exception.details["reason"]), ("CONFIG_ERROR", "No existe configuración de columnas Excel para 'X'."))
        short = SpyRepo(self.repos[s.config.SPECIAL_SEGMENTS], "x")
        short.get_columns_excel = lambda str_id: ["A", "B"]
        with self.assertRaises(AppError) as ctx:
            LoadSpecialSegmentsUseCase(short, self.control).execute(b"x", "ana", "Tasas segmentos especiales")
        self.assertEqual(ctx.exception.code, "CONFIG_ERROR")


class ConfGridScriptTest(unittest.TestCase):
    def test_script_idempotente_con_las_columnas_de_cada_hu(self):
        import os
        with open(os.path.join(s.ROOT, "db", "sql_ola4", "14_conf_grid_ola4.sql"), encoding="utf-8") as fh:
            text = fh.read()
        self.assertIn("MERGE ADMMPP.TBL_CONF_GRID", text)
        self.assertIn("ISJSON", text)
        for grid, columns in ((s.config.GRID_ID_SPECIAL_SEGMENTS, s.config.CONFIG_JSON_SPECIAL_SEGMENTS["VALID_COLUMNS"]),
                              (s.config.GRID_ID_COMMERCIAL_PLANT, s.config.CONFIG_JSON_COMMERCIAL_PLANT["VALID_COLUMNS"])):
            self.assertIn("N'%s'" % grid, text)
            self.assertIn("N'%s'" % json.dumps(columns, ensure_ascii=False, separators=(",", ":")), text)


if __name__ == "__main__":
    unittest.main()
