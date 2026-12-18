"""HU-VIV_020 RP Actual Vivienda, flujo de la plantilla_backend_cargue v1: entidad VivRpActual, repositorio
VivRpActualRepository y caso de uso LoadVivRpActualUseCase (columnas desde TBL_CONF_GRID, 'Error en la fila N', bulk_upsert)."""
import json
import unittest
from unittest import mock

import support as s
import viv_cargue_support as v
from application.use_cases.load_viv_rp_actual_use_case import GRID_ID, LoadVivRpActualUseCase
from domain.entities.parameters_home_loan.viv_rp_actual import VivRpActual
from infrastructure.repositories.viv_rp_actual_repository import VivRpActualRepository
from utils.errors import AppError
from xlsx_writer import build_xlsx

SEG, LIN, CLU, RCL = "SEG_FICTICIO_A", "LINEA_FICTICIA_1", "CLUSTER_FICTICIO_1", "RANGO_CLUSTER_FICTICIO_A"


def args(**over):
    base = dict(segmento=SEG, linea=LIN, rango_inferior_rp_actual=-20.0, cluster=CLU, rango_cluster=RCL, piso_rp_actual=-10.0,
                techo_rp_actual=12.5, pond_portafolio_actual=60.0, pond_portafolio_nuevo=40.0, user="ana.ficticia")
    base.update(over)
    return base


def xrow(seg=SEG, lin=LIN, rango=-20, cl=CLU, rc=RCL, piso=-10, techo=12.5, pa=60, pn=40):
    return [seg, lin, rango, cl, rc, piso, techo, pa, pn]


def xl(rows, header=v.RP_COLUMNS):
    return build_xlsx([header] + rows)


def use_case(db=None):
    db = db or v.RpActualSpDb({GRID_ID: json.dumps(v.RP_COLUMNS, ensure_ascii=False)})
    return LoadVivRpActualUseCase(VivRpActualRepository(db)), db


class EntityTest(unittest.TestCase):
    def test_to_dict_cada_propiedad_con_su_valor(self):
        with mock.patch("domain.entities.parameters_home_loan.viv_rp_actual.get_current_date") as clock:
            import datetime
            clock.return_value = datetime.datetime(2026, 12, 18, 9, 30, 5)
            d = VivRpActual(**args(rango_inferior_rp_actual=-20.5, piso_rp_actual=-10.25, techo_rp_actual=12.5, pond_portafolio_actual=61.0, pond_portafolio_nuevo=39.0)).to_dict()
        self.assertEqual(d, {"Segmento": SEG, "Linea": LIN, "RangoInferiorRpActual": -20.5, "Cluster": CLU, "RangoCluster": RCL,
                             "PisoRpActual": -10.25, "TechoRpActual": 12.5, "PondPortafolioActual": 61.0, "PondPortafolioNuevo": 39.0,
                             "UserName": "ana.ficticia", "ProcessedDate": "2026-12-18 09:30:05"})

    def test_espacios_se_recortan_y_repr_nombra_la_clase(self):
        e = VivRpActual(**args(segmento="  " + SEG + " "))
        self.assertEqual(e.segmento, SEG)
        text = repr(e)
        self.assertTrue(text.startswith("VivRpActual("))
        for name in ("segmento", "linea", "rango_inferior_rp_actual", "cluster", "rango_cluster", "piso_rp_actual", "techo_rp_actual",
                     "pond_portafolio_actual", "pond_portafolio_nuevo", "user", "processed_date"):
            self.assertIn(name + "=", text)

    def test_obligatorios_cada_uno_con_su_mensaje(self):
        for field in ("segmento", "linea", "cluster", "rango_cluster", "user"):
            for bad in (None, "", "   "):
                with self.assertRaises(AppError) as cm:
                    VivRpActual(**args(**{field: bad}))
                self.assertEqual(cm.exception.code, "VALIDATION_ERROR")
                self.assertEqual(cm.exception.message, f"El campo '{field}' es obligatorio.")
                self.assertEqual(cm.exception.details["field"], field)

    def test_rangos_cada_campo_con_su_mensaje(self):
        cases = [("rango_inferior_rp_actual", (-10000000000, 100.1, float("nan"), "x", None), "-9999999999% y 100%"),
                 ("piso_rp_actual", (-100.1, 100.1, float("nan"), "x", None), "-100% y 100%"),
                 ("techo_rp_actual", (-0.1, 100.1, float("nan"), "x", None), "0% y 100%"),
                 ("pond_portafolio_actual", (-0.1, 100.1, float("nan"), "x", None), "0% y 100%"),
                 ("pond_portafolio_nuevo", (-0.1, 100.1, float("nan"), "x", None), "0% y 100%")]
        for field, bads, tail in cases:
            for bad in bads:
                with self.assertRaises(AppError) as cm:
                    VivRpActual(**args(**{field: bad}))
                self.assertEqual(cm.exception.message, f"El campo '{field}' debe estar entre {tail}.", (field, bad))
                self.assertEqual(cm.exception.details["field"], field)

    def test_limites_validos(self):
        VivRpActual(**args(rango_inferior_rp_actual=-9999999999, piso_rp_actual=-100, techo_rp_actual=0, pond_portafolio_actual=0, pond_portafolio_nuevo=100))
        VivRpActual(**args(rango_inferior_rp_actual=100, piso_rp_actual=100, techo_rp_actual=100))


class RepositoryTest(unittest.TestCase):
    def test_bulk_upsert_parametros_hacia_el_sp(self):
        db = v.FakeDb()
        items = [{"Segmento": "A"}]
        self.assertEqual(VivRpActualRepository(db).bulk_upsert(items), 1)
        (name, params), = db.sp_calls
        self.assertEqual(name, "ADMMPP_PR.SP_MERGE_VIV_TASAS_RNTB_PND_CT")
        self.assertEqual(json.loads(params["items_json"]), items)
        self.assertEqual(params["truncate"], 1)

    def test_bulk_upsert_envia_los_argumentos_de_la_plantilla(self):
        repo = VivRpActualRepository(v.FakeDb())
        with mock.patch.object(VivRpActualRepository, "bulk_execute_sp", return_value=3) as call:
            self.assertEqual(repo.bulk_upsert([{"a": 1}]), 3)
        call.assert_called_once_with(procedure_name="ADMMPP_PR.SP_MERGE_VIV_TASAS_RNTB_PND_CT", items=[{"a": 1}], batch_size=500, parameter_name="items_json",
                                    max_payload_bytes=5_000_000, min_batch_size=50, extra_params={"truncate": 1})

    def test_sp_rechaza_ok_cero_lanza_apperror_con_el_mensaje_del_sp(self):
        db = v.FakeDb(responder=lambda n, p: {"ok": False, "message": "mensaje del SP"})
        with self.assertRaises(AppError) as cm:
            VivRpActualRepository(db).bulk_upsert([{"a": 1}])
        self.assertEqual((cm.exception.message, cm.exception.code), ("mensaje del SP", "VALIDATION_ERROR"))

    def test_get_columns_excel(self):
        db = v.FakeDb({"VIV_RP_ACTUAL": json.dumps([" A ", "B", "B", "", 3])})
        repo = VivRpActualRepository(db)
        self.assertEqual(repo.get_columns_excel("  viv_rp_actual "), ["A", "B"])
        self.assertEqual(db.sql_calls[0][1], {"str_id": "VIV_RP_ACTUAL"})
        self.assertIn("ADMMPP.TBL_CONF_GRID", db.sql_calls[0][0])

    def test_get_columns_excel_errores(self):
        repo = VivRpActualRepository(v.FakeDb({"X_NULO": None, "X_JSON": "no json", "X_OBJ": "{}", "X_VACIO": "[]"}))
        for bad in ("", "  ", None):
            with self.assertRaisesRegex(ValueError, "obligatorio"):
                repo.get_columns_excel(bad)
        for str_id, text in (("NOEXISTE", "No existe configuración"), ("X_NULO", "no tiene COLUMNS_EXCEL"), ("X_JSON", "JSON válido"),
                             ("X_OBJ", "array JSON"), ("X_VACIO", "columnas válidas")):
            with self.assertRaisesRegex(ValueError, text):
                repo.get_columns_excel(str_id)


class UseCaseTest(unittest.TestCase):
    def test_flujo_completo_con_el_doble_del_sp(self):
        uc, db = use_case()
        total = uc.execute(xl([xrow(rango=-20), xrow(rango=-10, pa=55, pn=45)]), "ana.ficticia", "rp_actual")
        self.assertEqual(total, 2)
        self.assertEqual(db.sql_calls[0][1], {"str_id": "VIV_RP_ACTUAL"})
        sent = json.loads(db.sp_calls[0][1]["items_json"])
        self.assertEqual(db.sp_calls[0][1]["truncate"], 1)
        self.assertEqual(sent[1]["RangoInferiorRpActual"], -10.0)
        self.assertEqual(sent[1]["PondPortafolioActual"], 55.0)
        self.assertEqual(sent[1]["UserName"], "ana.ficticia")
        self.assertEqual(len(db.table), 2)

    def test_bulk_upsert_recibe_la_lista_de_to_dict_y_columnas_de_la_grid(self):
        repo = mock.Mock(spec=["get_columns_excel", "bulk_upsert"])
        repo.get_columns_excel.return_value = v.RP_COLUMNS
        repo.bulk_upsert.return_value = 1
        self.assertEqual(LoadVivRpActualUseCase(repo).execute(xl([xrow()]), "ana", "caso"), 1)
        repo.get_columns_excel.assert_called_once_with("viv_rp_actual")
        (sent,), _ = repo.bulk_upsert.call_args
        self.assertEqual(len(sent), 1)
        self.assertEqual(set(sent[0]), {"Segmento", "Linea", "RangoInferiorRpActual", "Cluster", "RangoCluster", "PisoRpActual", "TechoRpActual",
                                        "PondPortafolioActual", "PondPortafolioNuevo", "UserName", "ProcessedDate"})
        self.assertEqual((sent[0]["PisoRpActual"], sent[0]["TechoRpActual"]), (-10.0, 12.5))

    def test_las_columnas_vienen_de_la_grid_no_del_codigo(self):
        grid = {GRID_ID: json.dumps(v.RP_COLUMNS[:-1] + ["Otra_columna"])}
        uc, _ = use_case(v.FakeDb(grid))
        with self.assertRaises(AppError) as cm:
            uc.execute(xl([xrow()]), "ana", "caso")
        self.assertEqual(cm.exception.code, "VALIDATION_ERROR")
        self.assertIn("Otra_columna", cm.exception.message)

    def test_error_con_numero_de_fila(self):
        uc, _ = use_case()
        with self.assertRaises(AppError) as cm:
            uc.execute(xl([xrow(), xrow(rango=-10), xrow(rango=-5, techo=101)]), "ana", "rp_actual")
        self.assertEqual(cm.exception.message, "Error en la fila 4: El campo 'techo_rp_actual' debe estar entre 0% y 100%.")
        self.assertEqual(cm.exception.code, "VALIDATION_ERROR")
        self.assertEqual((cm.exception.details["fila_excel"], cm.exception.details["case_name"], cm.exception.details["field"]), (4, "rp_actual", "techo_rp_actual"))

    def test_porcentaje_como_texto_se_convierte(self):
        repo = mock.Mock(spec=["get_columns_excel", "bulk_upsert"])
        repo.get_columns_excel.return_value = v.RP_COLUMNS
        LoadVivRpActualUseCase(repo).execute(xl([xrow(piso="-10,5%", techo="12.5 %")]), "ana", "caso")
        sent = repo.bulk_upsert.call_args[0][0][0]
        self.assertEqual((sent["PisoRpActual"], sent["TechoRpActual"]), (-10.5, 12.5))

    def test_porcentaje_no_numerico_informa_fila(self):
        uc, _ = use_case()
        with self.assertRaises(AppError) as cm:
            uc.execute(xl([xrow(piso="abc")]), "ana", "caso")
        self.assertTrue(cm.exception.message.startswith("Error en la fila 2: "))

    def test_entrada_requerida(self):
        uc, db = use_case()
        for args_ in ((b"", "ana", "c"), (b"x", "", "c"), (b"x", "ana", "")):
            with self.assertRaises(AppError) as cm:
                uc.execute(*args_)
            self.assertEqual(cm.exception.code, "BAD_REQUEST")
        self.assertEqual(db.sql_calls, [])

    def test_config_error_sin_bulk_upsert(self):
        with self.assertRaises(AppError) as cm:
            LoadVivRpActualUseCase(object()).execute(xl([xrow()]), "ana", "caso")
        self.assertEqual(cm.exception.code, "CONFIG_ERROR")

    def test_config_error_si_falta_la_grid(self):
        uc, _ = use_case(v.FakeDb({}))
        with self.assertRaises(AppError) as cm:
            uc.execute(xl([xrow()]), "ana", "caso")
        self.assertEqual(cm.exception.code, "CONFIG_ERROR")
        self.assertIn("No existe configuración", cm.exception.details["reason"])

    def test_parse_error_archivo_no_xlsx(self):
        uc, _ = use_case()
        with self.assertRaises(AppError) as cm:
            uc.execute(b"no es un xlsx", "ana", "caso")
        self.assertEqual(cm.exception.code, "PARSE_ERROR")

    def test_estructura_columna_faltante_duplicada_y_vacio(self):
        uc, _ = use_case()
        with self.assertRaisesRegex(AppError, "Faltan columnas") as cm:
            uc.execute(xl([xrow()[:-1]], header=v.RP_COLUMNS[:-1]), "ana", "caso")
        self.assertEqual(cm.exception.code, "VALIDATION_ERROR")
        with self.assertRaisesRegex(AppError, "duplicadas"):
            uc.execute(xl([xrow() + [1]], header=v.RP_COLUMNS + ["Piso_RP_actual"]), "ana", "caso")
        with self.assertRaisesRegex(AppError, "no tiene registros"):
            uc.execute(xl([]), "ana", "caso")

    def test_columna_adicional_se_ignora_y_encabezado_sin_distinguir_mayusculas(self):
        header = [c.upper() for c in v.RP_COLUMNS] + ["Comentario"]
        uc, db = use_case()
        self.assertEqual(uc.execute(xl([xrow() + ["x"]], header=header), "ana", "caso"), 1)

    def test_el_sp_rechaza_y_su_mensaje_llega_tal_cual(self):
        uc, _ = use_case()
        with self.assertRaises(AppError) as cm:
            uc.execute(xl([xrow(seg="SEG_NO_EXISTE")]), "ana", "caso")
        self.assertEqual(cm.exception.message, "Los siguientes segmentos no se encuentran parametrizados: SEG_NO_EXISTE")
        with self.assertRaises(AppError) as cm:
            uc.execute(xl([xrow(), xrow()]), "ana", "caso")
        self.assertTrue(cm.exception.message.startswith("El registro que intenta cargar ya existe para la llave Segmento=SEG_FICTICIO_A, Línea="))

    def test_error_de_base_es_db_write_error(self):
        def boom(name, params):
            raise RuntimeError("conexion perdida")
        uc, _ = use_case(v.FakeDb({GRID_ID: json.dumps(v.RP_COLUMNS, ensure_ascii=False)}, responder=boom))
        with self.assertRaises(AppError) as cm:
            uc.execute(xl([xrow()]), "ana", "caso")
        self.assertEqual(cm.exception.code, "DB_WRITE_ERROR")

    def test_reglas_por_confirmar_conmutables(self):
        uc, _ = use_case()
        with self.assertRaises(AppError) as cm:   # S020-3 activa por defecto
            uc.execute(xl([xrow(), xrow(rango=-10, pa=60, pn=30)]), "ana", "caso")
        self.assertEqual((cm.exception.code, cm.exception.details["fila_excel"]), ("PONDERACION_NO_SUMA_100", 3))
        self.assertTrue(cm.exception.message.startswith("Error en la fila 3: "))
        with self.assertRaises(AppError) as cm:   # S020-2 activa por defecto: rango repetido dentro de clúster y rango clúster
            uc.execute(xl([xrow(seg="SEG_FICTICIO_A"), xrow(seg="SEG_FICTICIO_B")]), "ana", "caso")
        self.assertEqual(cm.exception.code, "ESCALA_RANGO_REPETIDO")
        with mock.patch.dict("os.environ", {"RP_ACTUAL_FLAGS_JSON": json.dumps({"validar_ponderacion": False, "escala_estricta": False, "validar_piso_le_techo": True})}):
            with self.assertRaises(AppError) as cm:   # S020-6 encendida
                uc.execute(xl([xrow(piso=20, techo=10, pa=10, pn=10)]), "ana", "caso")
            self.assertEqual(cm.exception.code, "PISO_MAYOR_TECHO")


if __name__ == "__main__":
    unittest.main()
