"""Cargue Excel de las HU VIV_014, 015, 016, 018, 019, 021 y 022 con la plantilla plantilla_backend_cargue v1: entidad Viv*, repositorio
Viv*Repository, caso de uso LoadViv*UseCase y script de TBL_CONF_GRID. Una sola suite dirigida por datos (un caso por HU).
El repositorio usa el doble en memoria del acceso a datos (in_memory_viv_bulk_db), que reproduce el SP con su mismo contrato ok/message."""
import glob
import json
import math
import os
import re
import unittest
from unittest import mock

import support as s
from application.use_cases.load_viv_aju_cumplmnt_ro_use_case import LoadVivAjuCumplmntRoUseCase
from application.use_cases.load_viv_costo_riesgo_pi_use_case import LoadVivCostoRiesgoPiUseCase
from application.use_cases.load_viv_costo_riesgo_use_case import LoadVivCostoRiesgoUseCase
from application.use_cases.load_viv_factor_ajuste_ftp_use_case import LoadVivFactorAjusteFtpUseCase
from application.use_cases.load_viv_opex_use_case import LoadVivOpexUseCase
from application.use_cases.load_viv_otros_ing_egr_use_case import LoadVivOtrosIngEgrUseCase
from application.use_cases.load_viv_rentab_obj_use_case import LoadVivRentabObjUseCase
from domain.entities.parameters_home_loan.viv_aju_cumplmnt_ro import VivAjuCumplmntRo
from domain.entities.parameters_home_loan.viv_costo_riesgo import VivCostoRiesgo
from domain.entities.parameters_home_loan.viv_costo_riesgo_pi import VivCostoRiesgoPi
from domain.entities.parameters_home_loan.viv_factor_ajuste_ftp import VivFactorAjusteFtp
from domain.entities.parameters_home_loan.viv_opex import VivOpex
from domain.entities.parameters_home_loan.viv_otros_ing_egr import VivOtrosIngEgr
from domain.entities.parameters_home_loan.viv_rentab_obj import VivRentabObj
from infrastructure.repositories.adjustment_compliance_target_profitability_home_loan_repository import AdjustmentComplianceTargetProfitabilityHomeLoanRepository
from infrastructure.repositories.ftp_rate_home_loan_repository import FtpRateHomeLoanRepository
from infrastructure.repositories.generic_bulk_repository import GenericBulkRepository
from infrastructure.repositories.in_memory_viv_bulk_db import InMemoryVivBulkDb
from infrastructure.repositories.other_income_expenses_home_loan_repository import OtherIncomeExpensesHomeLoanRepository
from infrastructure.repositories.risk_cost_home_loan_repository import RiskCostHomeLoanRepository
from infrastructure.repositories.risk_cost_pi_home_loan_repository import RiskCostPiHomeLoanRepository
from infrastructure.repositories.sp_spec import NOT_FOUND, Cat, Int, Pct, SpSpec
from infrastructure.repositories.target_profitability_home_loan_repository import TargetProfitabilityHomeLoanRepository
from infrastructure.repositories.viv_aju_cumplmnt_ro_repository import VivAjuCumplmntRoRepository
from infrastructure.repositories.viv_costo_riesgo_pi_repository import VivCostoRiesgoPiRepository
from infrastructure.repositories.viv_costo_riesgo_repository import VivCostoRiesgoRepository
from infrastructure.repositories.viv_factor_ajuste_ftp_repository import VivFactorAjusteFtpRepository
from infrastructure.repositories.viv_opex_repository import VivOpexRepository
from infrastructure.repositories.viv_otros_ing_egr_repository import VivOtrosIngEgrRepository
from infrastructure.repositories.viv_rentab_obj_repository import VivRentabObjRepository
from application.use_cases.load_opex_home_loan_params_use_case import LoadOpexHomeLoanParamsUseCase
from application.use_cases.load_ftp_rate_home_loan_params_use_case import LoadFtpRateHomeLoanParamsUseCase
from application.use_cases.load_risk_cost_home_loan_params_use_case import LoadRiskCostHomeLoanParamsUseCase
from application.use_cases.load_risk_cost_pi_home_loan_params_use_case import LoadRiskCostPiHomeLoanParamsUseCase
from application.use_cases.load_other_income_expenses_home_loan_params_use_case import LoadOtherIncomeExpensesHomeLoanParamsUseCase
from application.use_cases.load_target_profitability_home_loan_params_use_case import LoadTargetProfitabilityHomeLoanParamsUseCase
from application.use_cases.load_adjustment_compliance_target_profitability_home_loan_params_use_case import LoadAdjustmentComplianceTargetProfitabilityHomeLoanParamsUseCase
from utils.errors import AppError

SQL_DIR = os.path.join(s.ROOT, "db", "sql")
INT32 = 2**31 - 1
INT64 = 2**63 - 1
# VIV_018: el SP de esta rama es el del flujo anterior; el doble reproduce el SP alineado a la plantilla (SP_MERGE_VIV_TASAS_OPEX con @items_json y @truncate)
OPEX_SPEC = SpSpec(param_type="opex_vivienda", hu="VIV_018", sp="ADMMPP_PR.SP_MERGE_VIV_TASAS_OPEX", table="ADMMPP.TBL_VIV_TASAS_OPEX", real=False,
                   fields=(Cat("segmento", "segmentos", "NUM_ID_SEGMENTO", "Segmento", key=True), Cat("linea", "lineas", "NUM_ID_PRODUCTOS_TIPO_CREDITO", "Línea", key=True),
                           Int("rango_plazo_inferior", "NUM_RANGO_PLAZO_INFERIOR", "Rango plazo inferior", key=True), Int("rango_monto_inferior", "NUM_RANGO_MONTO_INFERIOR", "Rango monto inferior", hi=INT64, key=True),
                           Pct("opex_ea", "NUM_OPEX_EA", "OPEX EA", 0, 100)))

SEG, LIN, PROD, TASA, DEST, CLU, RCLU, EST = "SEG_FICTICIO_A", "LINEA_FICTICIA_1", "VIVIENDA", "TASA_FICTICIA_FIJA", "DESTINO_FICTICIO_1", "CLUSTER_FICTICIO_A", "RANGO_FICTICIO_1", "Nuevo"


def case(hu, entity, usecase, repo, old_use_case, spec, grid, sp, sql_file, fields, excel_row, kwargs, expected):
    """fields: (atributo, tipo, limite inferior, limite superior); expected: to_dict sin UserName ni ProcessedDate."""
    return dict(hu=hu, entity=entity, usecase=usecase, repo=repo, old=old_use_case, spec=spec, grid=grid, sp=sp, sql_file=sql_file, fields=fields,
                excel_row=excel_row, kwargs=kwargs, expected=expected)


CASES = [
    case("VIV_018", VivOpex, LoadVivOpexUseCase, VivOpexRepository, LoadOpexHomeLoanParamsUseCase, OPEX_SPEC, "viv_opex", "ADMMPP_PR.SP_MERGE_VIV_TASAS_OPEX", "31_conf_grid_viv_opex.sql",
         [("segmento", "text"), ("linea", "text"), ("rango_plazo_inferior", "int", 0, INT32), ("rango_monto_inferior", "int", 0, INT64), ("opex_ea", "pct", 0, 100)],
         [SEG, LIN, 60, 1000000, 0.0235], dict(segmento=SEG, linea=LIN, rango_plazo_inferior=60, rango_monto_inferior=1000000, opex_ea=2.35),
         {"Segmento": SEG, "Linea": LIN, "RangoPlazoInferior": 60, "RangoMontoInferior": 1000000, "OpexEa": 2.35}),
    case("VIV_014", VivFactorAjusteFtp, LoadVivFactorAjusteFtpUseCase, VivFactorAjusteFtpRepository, LoadFtpRateHomeLoanParamsUseCase, FtpRateHomeLoanRepository.SP_SPEC, "viv_factor_ajuste_ftp",
         "ADMMPP_PR.SP_MERGE_VIV_FACTOR_AJUSTE_FTP", "32_conf_grid_viv_factor_ajuste_ftp.sql",
         [("producto", "text"), ("tipo_tasa", "text"), ("plazo", "int", 1, INT32), ("factor_ajuste_ftp", "pct", -100, 100)],
         [PROD, TASA, 120, -0.0141], dict(producto=PROD, tipo_tasa=TASA, plazo=120, factor_ajuste_ftp=-1.41),
         {"Producto": PROD, "TipoTasa": TASA, "Plazo": 120, "FactorAjusteFtp": -1.41}),
    case("VIV_015", VivCostoRiesgo, LoadVivCostoRiesgoUseCase, VivCostoRiesgoRepository, LoadRiskCostHomeLoanParamsUseCase, RiskCostHomeLoanRepository.SP_SPEC, "viv_costo_riesgo",
         "ADMMPP_PR.SP_MERGE_VIV_COSTO_RIESGO", "33_conf_grid_viv_costo_riesgo.sql",
         [("segmento", "text"), ("linea", "text"), ("rango_plazo_inferior", "int", 0, 1000), ("rango_monto_inferior", "int", 0, INT64), ("rango_score_inferior", "int", 0, 1000),
          ("subrogacion", "bool"), ("estado_garantia", "text"), ("cor_score_ea", "pct", 0, 100)],
         [SEG, LIN, 36, 2500000, 650, "Sí", EST, 0.0125], dict(segmento=SEG, linea=LIN, rango_plazo_inferior=36, rango_monto_inferior=2500000, rango_score_inferior=650, subrogacion="Sí", estado_garantia=EST, cor_score_ea=1.25),
         {"Segmento": SEG, "Linea": LIN, "RangoPlazoInferior": 36, "RangoMontoInferior": 2500000, "RangoScoreInferior": 650, "Subrogacion": True, "EstadoGarantia": EST, "CorScoreEa": 1.25}),
    case("VIV_016", VivCostoRiesgoPi, LoadVivCostoRiesgoPiUseCase, VivCostoRiesgoPiRepository, LoadRiskCostPiHomeLoanParamsUseCase, RiskCostPiHomeLoanRepository.SP_SPEC, "viv_costo_riesgo_pi",
         "ADMMPP_PR.SP_MERGE_VIV_COSTO_RIESGO_PI", "34_conf_grid_viv_costo_riesgo_pi.sql",
         [("segmento", "text"), ("linea", "text"), ("rango_monto_inferior", "int", 0, INT64), ("rango_pi_inferior", "pct", 0, 100), ("subrogacion", "bool"), ("estado_garantia", "text"), ("cor_pi_ea", "pct", 0, 100)],
         [SEG, LIN, 3000000, 0.045, "No", "Usada", 0.0125], dict(segmento=SEG, linea=LIN, rango_monto_inferior=3000000, rango_pi_inferior=4.5, subrogacion=False, estado_garantia="Usada", cor_pi_ea=1.25),
         {"Segmento": SEG, "Linea": LIN, "RangoMontoInferior": 3000000, "RangoPiInferior": 4.5, "Subrogacion": False, "EstadoGarantia": "Usada", "CorPiEa": 1.25}),
    case("VIV_019", VivOtrosIngEgr, LoadVivOtrosIngEgrUseCase, VivOtrosIngEgrRepository, LoadOtherIncomeExpensesHomeLoanParamsUseCase, OtherIncomeExpensesHomeLoanRepository.SP_SPEC, "viv_otros_ing_egr",
         "ADMMPP_PR.SP_MERGE_VIV_OTROS_ING_EGR", "35_conf_grid_viv_otros_ing_egr.sql",
         [("segmento", "text"), ("linea", "text"), ("rango_plazo_inferior", "int", 1, INT32), ("rango_monto_inferior", "int", 0, INT64), ("otros_ingresos_egresos_ea", "pct", -100, 100), ("producto", "text")],
         [SEG, LIN, 60, 5000000, -0.0035], dict(segmento=SEG, linea=LIN, rango_plazo_inferior=60, rango_monto_inferior=5000000, otros_ingresos_egresos_ea=-0.35, producto=PROD),
         {"Segmento": SEG, "Linea": LIN, "RangoPlazoInferior": 60, "RangoMontoInferior": 5000000, "OtrosIngresosEgresosEa": -0.35, "Producto": PROD}),
    case("VIV_021", VivRentabObj, LoadVivRentabObjUseCase, VivRentabObjRepository, LoadTargetProfitabilityHomeLoanParamsUseCase, TargetProfitabilityHomeLoanRepository.SP_SPEC, "viv_rentab_obj",
         "ADMMPP_PR.SP_MERGE_VIV_RENTAB_OBJ", "36_conf_grid_viv_rentab_obj.sql",
         [("segmento", "text"), ("linea", "text"), ("destino", "text"), ("tipo_tasa", "text"), ("rango_score_inferior", "int", 0, 1000), ("rango_monto_inferior", "int", 0, INT64), ("rango_plazo_inferior", "int", 0, 1000),
          ("cluster", "text"), ("rango_cluster", "text"), ("rentabilidad_objetivo", "pct", -100, 100), ("cumplimiento_ro", "pct", -100, 100)],
         [SEG, LIN, DEST, TASA, 700, 4000000, 84, CLU, RCLU, 0.15, 0.9],
         dict(segmento=SEG, linea=LIN, destino=DEST, tipo_tasa=TASA, rango_score_inferior=700, rango_monto_inferior=4000000, rango_plazo_inferior=84, cluster=CLU, rango_cluster=RCLU, rentabilidad_objetivo=15.0, cumplimiento_ro=90.0),
         {"Segmento": SEG, "Linea": LIN, "Destino": DEST, "TipoTasa": TASA, "RangoScoreInferior": 700, "RangoMontoInferior": 4000000, "RangoPlazoInferior": 84, "Cluster": CLU, "RangoCluster": RCLU,
          "RentabilidadObjetivo": 15.0, "CumplimientoRo": 90.0}),
    case("VIV_022", VivAjuCumplmntRo, LoadVivAjuCumplmntRoUseCase, VivAjuCumplmntRoRepository, LoadAdjustmentComplianceTargetProfitabilityHomeLoanParamsUseCase, AdjustmentComplianceTargetProfitabilityHomeLoanRepository.SP_SPEC,
         "viv_aju_cumplmnt_ro", "ADMMPP_PR.SP_MERGE_VIV_AJU_CUMPLMNT_RO", "37_conf_grid_viv_aju_cumplmnt_ro.sql",
         [("segmento", "text"), ("linea", "text"), ("destino", "text"), ("tipo_tasa", "text"), ("cluster", "text"), ("rango_cluster", "text"), ("ajuste_cumplimiento_ro", "pct", -100, 100)],
         [SEG, LIN, DEST, TASA, CLU, RCLU, -0.02], dict(segmento=SEG, linea=LIN, destino=DEST, tipo_tasa=TASA, cluster=CLU, rango_cluster=RCLU, ajuste_cumplimiento_ro=-2.0),
         {"Segmento": SEG, "Linea": LIN, "Destino": DEST, "TipoTasa": TASA, "Cluster": CLU, "RangoCluster": RCLU, "AjusteCumplimientoRo": -2.0}),
]
STAMPS = {"UserName", "ProcessedDate"}


def headers(c):
    return [col.header for col in c["old"].COLUMNS]


def grid_db(c):
    return InMemoryVivBulkDb(c["spec"], {c["grid"]: headers(c)})


def excel(c, rows, header=None):
    return s.build_xlsx([header or headers(c)] + rows)


def raises(test, code, func, *args, **kwargs):
    with test.assertRaises(AppError) as ctx:
        func(*args, **kwargs)
    test.assertEqual(ctx.exception.code, code, ctx.exception.message)
    return ctx.exception


class EntidadTest(unittest.TestCase):
    def test_to_dict_trae_cada_propiedad_con_su_valor(self):
        for c in CASES:
            with self.subTest(c["hu"]):
                entity = c["entity"](user="ana.ficticia", **c["kwargs"])
                data = entity.to_dict()
                self.assertEqual({k: v for k, v in data.items() if k not in STAMPS}, c["expected"])
                self.assertEqual(data["UserName"], "ana.ficticia")
                self.assertRegex(data["ProcessedDate"], r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$")
                self.assertEqual(set(data), set(c["expected"]) | STAMPS)
                self.assertTrue(repr(entity).startswith(c["entity"].__name__ + "("))
                for attr in c["kwargs"]:
                    self.assertIn(attr, repr(entity))

    def test_plazo_y_monto_van_en_su_propia_clave(self):
        """Error original: RangoPlazoInferior se enviaba con el valor del monto."""
        data = VivOpex(segmento=SEG, linea=LIN, rango_plazo_inferior=60, rango_monto_inferior=1000000, opex_ea=2.35, user="ana").to_dict()
        self.assertEqual((data["RangoPlazoInferior"], data["RangoMontoInferior"]), (60, 1000000))
        data = VivCostoRiesgo(segmento=SEG, linea=LIN, rango_plazo_inferior=36, rango_monto_inferior=2500000, rango_score_inferior=650, subrogacion=True, estado_garantia=EST, cor_score_ea=1.25, user="ana").to_dict()
        self.assertEqual((data["RangoPlazoInferior"], data["RangoMontoInferior"], data["RangoScoreInferior"]), (36, 2500000, 650))

    def test_campos_obligatorios_y_rangos_cada_uno_con_su_mensaje(self):
        for c in CASES:
            for spec in c["fields"]:
                attr, kind = spec[0], spec[1]
                bad = {"text": [None, "   "], "int": ["abc", float("nan"), 1.5, spec[2] - 1 if kind == "int" else 0, spec[3] + 1 if kind == "int" else 0],
                       "pct": ["abc", float("nan"), spec[2] - 0.01 if kind == "pct" else 0, spec[3] + 0.01 if kind == "pct" else 0], "bool": ["quizas", None]}[kind]
                for value in bad:
                    with self.subTest(hu=c["hu"], field=attr, value=value):
                        error = raises(self, "VALIDATION_ERROR", c["entity"], user="ana", **dict(c["kwargs"], **{attr: value}))
                        self.assertEqual(error.details["field"], attr)
                        self.assertTrue(error.message.startswith(f"El campo '{attr}'"), error.message)
            with self.subTest(hu=c["hu"], field="user"):
                self.assertEqual(raises(self, "VALIDATION_ERROR", c["entity"], user="", **c["kwargs"]).details["field"], "user")

    def test_limites_validos(self):
        for c in CASES:
            for spec in c["fields"]:
                if spec[1] in ("int", "pct"):
                    top = spec[3] if spec[3] < INT64 else 10**12
                    for value in (spec[2], top):
                        with self.subTest(hu=c["hu"], field=spec[0], value=value):
                            data = c["entity"](user="ana", **dict(c["kwargs"], **{spec[0]: value})).to_dict()
                            self.assertEqual(data["".join(p.capitalize() for p in spec[0].split("_"))], value)

    def test_entero_se_envia_como_entero(self):
        data = VivOpex(segmento=SEG, linea=LIN, rango_plazo_inferior=60.0, rango_monto_inferior=1000000.0, opex_ea=0, user="ana").to_dict()
        self.assertIsInstance(data["RangoPlazoInferior"], int)
        self.assertIsInstance(data["RangoMontoInferior"], int)


class CasoDeUsoTest(unittest.TestCase):
    def repo(self, c):
        return c["repo"](grid_db(c))

    def test_carga_valida_llama_al_sp_con_la_lista_de_to_dict(self):
        for c in CASES:
            with self.subTest(c["hu"]):
                repo = self.repo(c)
                result = c["usecase"](repo).execute(excel(c, [c["excel_row"]]), "ana.ficticia", "caso")
                self.assertEqual(result, {"insertados": 1, "actualizados": 0, "afectados": 1})
                procedure, params = repo.db.calls[0]
                self.assertEqual((procedure, params["truncate"], len(repo.db.calls)), (c["sp"], 1, 1))
                items = json.loads(params["items_json"])
                self.assertEqual(len(items), 1)
                self.assertEqual({k: v for k, v in items[0].items() if k not in STAMPS}, c["expected"])
                self.assertEqual(items[0]["UserName"], "ana.ficticia")
                self.assertEqual(len(repo.db.table), 1)

    def test_columnas_salen_de_tbl_conf_grid_con_el_id_de_la_hu(self):
        for c in CASES:
            with self.subTest(c["hu"]):
                repo = self.repo(c)
                with mock.patch.object(repo, "get_columns_excel", wraps=repo.get_columns_excel) as spy:
                    c["usecase"](repo).execute(excel(c, [c["excel_row"]]), "ana", "caso")
                spy.assert_called_once_with(c["grid"])
                # la configuracion manda: si TBL_CONF_GRID pide una columna que el Excel no trae, el cargue se rechaza
                repo.db.grids[c["grid"].upper()] = headers(c) + ["Columna_nueva"]
                error = raises(self, "VALIDATION_ERROR", c["usecase"](repo).execute, excel(c, [c["excel_row"]]), "ana", "caso")
                self.assertIn("Columna_nueva", error.message)
                # y se ignora una columna del Excel que la configuracion no pide
                repo.db.grids[c["grid"].upper()] = headers(c)
                header = headers(c) + ["Extra"]
                self.assertEqual(c["usecase"](repo).execute(excel(c, [c["excel_row"] + ["x"]], header), "ana", "caso")["insertados"], 1)

    def test_error_de_fila_con_numero_de_fila_excel(self):
        for c in CASES:
            pct = next(i for i, f in enumerate(c["fields"]) if f[1] == "pct" and f[0] in headers_attr(c))
            bad = list(c["excel_row"])
            bad[pct] = "abc"
            with self.subTest(c["hu"]):
                error = raises(self, "VALIDATION_ERROR", c["usecase"](self.repo(c)).execute, excel(c, [c["excel_row"], bad]), "ana", "caso")
                self.assertTrue(error.message.startswith("Error en la fila 3: "), error.message)
                self.assertEqual((error.details["fila_excel"], error.details["case_name"]), (3, "caso"))
                # un valor fuera de rango tambien lleva el numero de fila (la entidad lo rechaza antes del SP)
                over = list(c["excel_row"])
                over[pct] = 5000
                error = raises(self, "VALIDATION_ERROR", c["usecase"](self.repo(c)).execute, excel(c, [over]), "ana", "caso")
                self.assertTrue(error.message.startswith("Error en la fila 2: "), error.message)
                self.assertEqual(error.details["field"], c["fields"][pct][0])

    def test_filas_vacias_se_descartan_y_el_numero_de_fila_es_el_del_excel(self):
        c = CASES[0]
        bad = list(c["excel_row"])
        bad[4] = "abc"
        error = raises(self, "VALIDATION_ERROR", c["usecase"](self.repo(c)).execute, excel(c, [c["excel_row"], [None] * 5, bad]), "ana", "caso")
        self.assertIn("Error en la fila 4:", error.message)

    def test_mensaje_del_sp_se_devuelve_como_error(self):
        for c in CASES:
            with self.subTest(c["hu"]):
                row = list(c["excel_row"])
                row[0] = "NO_EXISTE"
                repo = self.repo(c)
                error = raises(self, "VALIDATION_ERROR", c["usecase"](repo).execute, excel(c, [row]), "ana", "caso")
                spec = c["spec"]
                self.assertEqual(error.message, NOT_FOUND[spec.fields[0].catalog] + "NO_EXISTE")
                self.assertEqual(repo.db.table, [])  # todo o nada

    def test_duplicados_en_el_archivo_los_rechaza_el_sp(self):
        for c in CASES:
            with self.subTest(c["hu"]):
                error = raises(self, "VALIDATION_ERROR", c["usecase"](self.repo(c)).execute, excel(c, [c["excel_row"], c["excel_row"]]), "ana", "caso")
                self.assertRegex(error.message, "ya existe|duplicados")  # texto propio del SP de cada HU (VIV_016: SP real)

    def test_archivo_sin_registros(self):
        c = CASES[1]
        error = raises(self, "VALIDATION_ERROR", c["usecase"](self.repo(c)).execute, excel(c, []), "ana", "caso")
        self.assertEqual(error.message, "No se encontraron registros para procesar.")

    def test_entrada_requerida(self):
        for c in CASES:
            for args in ((b"", "ana", "caso"), (b"x", "", "caso"), (b"x", "ana", "")):
                with self.subTest(hu=c["hu"], args=args):
                    error = raises(self, "BAD_REQUEST", c["usecase"](self.repo(c)).execute, *args)
                    self.assertEqual(error.message, "File, user y case_name son requeridos.")

    def test_config_error_si_el_repositorio_no_tiene_bulk_upsert(self):
        for c in CASES:
            with self.subTest(c["hu"]):
                raises(self, "CONFIG_ERROR", c["usecase"](object()).execute, b"x", "ana", "caso")

    def test_config_error_si_no_hay_columnas_en_tbl_conf_grid(self):
        c = CASES[0]
        repo = c["repo"](InMemoryVivBulkDb(c["spec"], {}))
        error = raises(self, "CONFIG_ERROR", c["usecase"](repo).execute, excel(c, [c["excel_row"]]), "ana", "caso")
        self.assertIn(c["grid"].upper(), error.details["reason"])

    def test_archivo_ilegible_es_parse_error(self):
        c = CASES[0]
        raises(self, "PARSE_ERROR", c["usecase"](self.repo(c)).execute, b"no es un xlsx", "ana", "caso")

    def test_columna_faltante_y_columna_duplicada(self):
        c = CASES[0]
        error = raises(self, "VALIDATION_ERROR", c["usecase"](self.repo(c)).execute, excel(c, [c["excel_row"][:4]], headers(c)[:4]), "ana", "caso")
        self.assertIn("OPEX_EA", error.message)
        error = raises(self, "VALIDATION_ERROR", c["usecase"](self.repo(c)).execute, excel(c, [c["excel_row"] + [1]], headers(c) + ["segmento"]), "ana", "caso")
        self.assertIn("duplicadas", error.message)

    def test_error_de_base_de_datos_es_db_write_error(self):
        for c in CASES:
            with self.subTest(c["hu"]):
                repo = self.repo(c)
                with mock.patch.object(repo, "bulk_upsert", side_effect=RuntimeError("sin conexion")):
                    error = raises(self, "DB_WRITE_ERROR", c["usecase"](repo).execute, excel(c, [c["excel_row"]]), "ana", "caso")
                self.assertEqual(error.details["reason"], "sin conexion")

    def test_reemplazo_total(self):
        c = CASES[1]
        repo = self.repo(c)
        other = [PROD, "TASA_FICTICIA_VARIABLE", 60, 0.01]
        c["usecase"](repo).execute(excel(c, [c["excel_row"], other]), "ana", "caso")
        self.assertEqual(len(repo.db.table), 2)
        c["usecase"](repo).execute(excel(c, [other]), "ana", "caso")
        self.assertEqual(len(repo.db.table), 1)

    def test_porcentajes_aceptan_fraccion_texto_con_signo_y_coma(self):
        c = CASES[0]
        for cell, expected in ((0.125, 12.5), ("12.5%", 12.5), ("0,125", 12.5), (1, 100.0), (0, 0.0)):
            with self.subTest(cell=cell):
                repo = self.repo(c)
                row = list(c["excel_row"])
                row[4] = cell
                c["usecase"](repo).execute(excel(c, [row]), "ana", "caso")
                self.assertEqual(json.loads(repo.db.calls[0][1]["items_json"])[0]["OpexEa"], expected)

    def test_viv_019_agrega_el_producto_fijo_de_la_hu(self):
        c = next(x for x in CASES if x["hu"] == "VIV_019")
        repo = self.repo(c)
        c["usecase"](repo).execute(excel(c, [c["excel_row"]]), "ana", "caso")
        self.assertEqual(json.loads(repo.db.calls[0][1]["items_json"])[0]["Producto"], PROD)


def headers_attr(c):
    return {f[0] for f in c["fields"]}


class RepositorioTest(unittest.TestCase):
    def test_bulk_upsert_envia_los_parametros_de_la_plantilla(self):
        for c in CASES:
            with self.subTest(c["hu"]):
                repo = c["repo"](grid_db(c))
                with mock.patch.object(repo, "bulk_execute_sp", return_value={"afectados": 2}) as call:
                    self.assertEqual(repo.bulk_upsert([{"a": 1}]), {"afectados": 2})
                call.assert_called_once_with(procedure_name=c["sp"], items=[{"a": 1}], batch_size=500, parameter_name="items_json", max_payload_bytes=5_000_000, min_batch_size=50, extra_params={"truncate": 1})
                with mock.patch.object(repo, "bulk_execute_sp") as call:
                    repo.bulk_upsert([], batch_size=10)
                self.assertEqual(call.call_args.kwargs["batch_size"], 10)

    def test_el_sp_es_el_mismo_del_contrato_de_la_rama(self):
        for c in CASES:
            with self.subTest(c["hu"]):
                self.assertEqual(c["spec"].sp, c["sp"])

    def test_todas_las_propiedades_de_to_dict_las_lee_el_sp(self):
        """to_dict() trae EXACTAMENTE las propiedades PascalCase del SP (SpSpec) mas Producto (VIV_019), UserName y ProcessedDate."""
        for c in CASES:
            with self.subTest(c["hu"]):
                names = {f.json for f in c["spec"].fields} | ({"Producto"} if c["spec"].uses_product else set())
                self.assertEqual(set(c["expected"]), names)

    def get_columns(self, db_rows):
        class Db:
            calls = []

            def fetch_all(self, sql, params=None):
                self.calls.append((sql, params))
                return db_rows
        repo = VivOpexRepository(Db())
        return repo, Db

    def test_get_columns_excel(self):
        repo, db = self.get_columns([(json.dumps([" Segmento ", "Línea", "Segmento", "", None, 5, "OPEX_EA"]),)])
        self.assertEqual(repo.get_columns_excel("  viv_opex "), ["Segmento", "Línea", "OPEX_EA"])
        sql, params = db.calls[0]
        self.assertIn("ADMMPP.TBL_CONF_GRID", sql)
        self.assertEqual(params, {"str_id": "VIV_OPEX"})
        self.assertNotIn("viv_opex", sql.lower())  # sin concatenar la entrada

    def test_get_columns_excel_errores(self):
        for rows, message in (([], "No existe configuración de columnas Excel para 'X'."), ([(None,)], "La configuración 'X' no tiene COLUMNS_EXCEL."),
                              ([("{no",)], "COLUMNS_EXCEL de 'X' no contiene un JSON válido."), ([(5,)], "COLUMNS_EXCEL de 'X' no contiene un JSON válido."),
                              ([('{"a": 1}',)], "COLUMNS_EXCEL de 'X' debe ser un array JSON."), ([("[]",)], "COLUMNS_EXCEL de 'X' no contiene columnas válidas."),
                              ([('[" ", 3]',)], "COLUMNS_EXCEL de 'X' no contiene columnas válidas.")):
            with self.subTest(rows=rows):
                repo, _ = self.get_columns(rows)
                with self.assertRaises(ValueError) as ctx:
                    repo.get_columns_excel("x")
                self.assertEqual(str(ctx.exception), message)
        repo, _ = self.get_columns([])
        for bad in (None, "", "   ", 5):
            with self.assertRaises(ValueError):
                repo.get_columns_excel(bad)

    def test_get_columns_excel_de_cada_repositorio(self):
        for c in CASES:
            with self.subTest(c["hu"]):
                self.assertEqual(c["repo"](grid_db(c)).get_columns_excel(c["grid"]), headers(c))


class LotesTest(unittest.TestCase):
    """GenericBulkRepository (sustituto de sandbox): lotes, truncate solo en el primer lote y rechazo del SP."""

    class Db:
        def __init__(self, reject_on=None):
            self.calls, self.reject_on = [], reject_on

        def execute_sp(self, name, params):
            self.calls.append((name, params))
            if self.reject_on == len(self.calls):
                return {"ok": 0, "message": "rechazado por el SP", "insertados": None, "actualizados": None, "afectados": None}
            n = len(json.loads(params["items_json"]))
            return {"ok": 1, "message": None, "insertados": n, "actualizados": 0, "afectados": n}

    def run_bulk(self, db, items, **kw):
        args = dict(batch_size=500, max_payload_bytes=5_000_000, min_batch_size=50)
        args.update(kw)
        return GenericBulkRepository(db).bulk_execute_sp(procedure_name="SP", items=items, parameter_name="items_json", extra_params={"truncate": 1}, **args)

    def test_un_lote_y_totales(self):
        db = self.Db()
        self.assertEqual(self.run_bulk(db, [{"a": i} for i in range(3)]), {"insertados": 3, "actualizados": 0, "afectados": 3})
        self.assertEqual([p["truncate"] for _, p in db.calls], [1])

    def test_varios_lotes_truncan_solo_el_primero(self):
        db = self.Db()
        self.assertEqual(self.run_bulk(db, [{"a": i} for i in range(1200)])["insertados"], 1200)
        self.assertEqual([len(json.loads(p["items_json"])) for _, p in db.calls], [500, 500, 200])
        self.assertEqual([p["truncate"] for _, p in db.calls], [1, 0, 0])

    def test_lote_se_parte_si_supera_el_tamano_maximo(self):
        db = self.Db()
        self.run_bulk(db, [{"a": "x" * 100}] * 200, max_payload_bytes=5000, min_batch_size=50)
        sizes = [len(json.loads(p["items_json"])) for _, p in db.calls]
        self.assertEqual(sum(sizes), 200)
        self.assertTrue(all(n >= 50 for n in sizes), sizes)
        self.assertGreater(len(sizes), 1)

    def test_sin_items_llama_una_vez_con_arreglo_vacio(self):
        db = self.Db()
        self.run_bulk(db, [])
        self.assertEqual([p["items_json"] for _, p in db.calls], ["[]"])

    def test_rechazo_del_sp_es_app_error_con_su_mensaje(self):
        error = raises(self, "VALIDATION_ERROR", self.run_bulk, self.Db(reject_on=1), [{"a": 1}])
        self.assertEqual(error.message, "rechazado por el SP")


class ScriptsTblConfGridTest(unittest.TestCase):
    def read(self, name):
        with open(os.path.join(SQL_DIR, name), encoding="utf-8") as fh:
            return fh.read()

    def test_un_script_por_hu_con_su_fila_idempotente(self):
        for c in CASES:
            with self.subTest(c["hu"]):
                text = self.read(c["sql_file"])
                self.assertIn(f"N'{c['grid']}' AS STR_ID", text)
                self.assertRegex(text, r"MERGE ADMMPP\.TBL_CONF_GRID")
                self.assertIn("WHEN MATCHED THEN UPDATE", text)
                self.assertIn("WHEN NOT MATCHED THEN INSERT", text)
                self.assertNotRegex(text, r"(?m)^\s*(DELETE|TRUNCATE|DROP)\b")
                columns = json.loads(re.search(r"N'(\[.*?\])' AS COLUMNS_EXCEL", text).group(1))
                self.assertEqual(columns, headers(c))  # en el orden de la HU y con los mismos encabezados que el cargue existente

    def test_numeracion_sin_huecos_ni_repetidos(self):
        numbers = [os.path.basename(f)[:2] for f in glob.glob(os.path.join(SQL_DIR, "*.sql"))]
        self.assertEqual(len(numbers), len(set(numbers)))
        grid = sorted(f for f in os.listdir(SQL_DIR) if "_conf_grid_" in f)
        self.assertEqual([f[:2] for f in grid], ["31", "32", "33", "34", "35", "36", "37"])

    def test_los_id_de_grid_son_unicos(self):
        self.assertEqual(len({c["grid"] for c in CASES}), len(CASES))


if __name__ == "__main__":
    unittest.main()
