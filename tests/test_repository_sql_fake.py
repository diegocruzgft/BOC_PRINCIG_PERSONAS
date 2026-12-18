"""Repositorios SQL con una conexion FALSA (sin SQL Server ni pyodbc): comprueban las sentencias que arma el repositorio y como interpreta la
fila de salida del SP (ok, message, insertados, actualizados, afectados). NO prueban el SQL: eso solo corre contra un SQL Server."""
import json
import unittest
from collections import namedtuple
from datetime import datetime

import support as s  # noqa: F401  (ruta del backend)
from domain.exceptions import RepositoryError
from infrastructure.repositories.ftp_rate_home_loan_repository import FtpRateHomeLoanRepository
from infrastructure.repositories.risk_cost_home_loan_repository import RiskCostHomeLoanRepository
from infrastructure.repositories.target_profitability_home_loan_repository import TargetProfitabilityHomeLoanRepository

SpRow = namedtuple("SpRow", "ok message insertados actualizados afectados")


class FakeConn:
    def __init__(self, results=None, fail_on=None):
        self.calls, self.results, self.fail_on = [], list(results or []), fail_on

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def cursor(self):
        return self

    def execute(self, sql, params=()):
        self.calls.append((sql, list(params)))
        if self.fail_on and self.fail_on in sql:
            raise RuntimeError("boom")
        self._res = self.results.pop(0) if self.results else []
        return self

    def fetchone(self):
        return self._res[0] if self._res else None

    def fetchall(self):
        return self._res


class RepositorySqlTest(unittest.TestCase):
    WHEN = datetime(2026, 12, 18, 10, 0, 0)

    def test_merge_llama_el_sp_con_items_json_y_truncate_y_audita_exitoso(self):
        cn = FakeConn(results=[[(5,)], [SpRow(True, None, 3, 0, 3)], []])
        repo = TargetProfitabilityHomeLoanRepository(connect=lambda: cn)
        res = repo.merge('[{"Segmento": "A"}]', True, "ana", "f.xlsx", self.WHEN)
        self.assertEqual((res.ok, res.message, res.insertados, res.actualizados, res.afectados, res.registros_anteriores), (True, None, 3, 0, 3, 5))
        self.assertEqual(cn.calls[0][0], "SELECT COUNT(*) FROM ADMMPP_PR.VW_VIV_RENTAB_OBJ")
        self.assertEqual(cn.calls[1], ("EXEC ADMMPP_PR.SP_MERGE_VIV_RENTAB_OBJ @items_json=?, @truncate=?", ['[{"Segmento": "A"}]', 1]))
        sql, args = cn.calls[2]
        self.assertIn("INSERT INTO ADMMPP.TBL_VIV_AUDITORIA_RENTAB_OBJ", sql)
        self.assertEqual(args[:7], [self.WHEN, "ana", "EXITOSO", "f.xlsx", 3, 5, None])

    def test_rechazo_del_sp_se_audita_con_su_mensaje_y_no_lanza(self):
        cn = FakeConn(results=[[(0,)], [SpRow(False, "El campo X debe estar entre 0 y 1.", None, None, None)], []])
        res = RiskCostHomeLoanRepository(connect=lambda: cn).merge("[]", True, "ana", "f.xlsx", self.WHEN)
        self.assertEqual((res.ok, res.message, res.insertados), (False, "El campo X debe estar entre 0 y 1.", None))
        sql, args = cn.calls[2]
        self.assertIn("INSERT INTO ADMMPP.TBL_VIV_AUDITORIA_CARGUES", sql)   # VIV_015: auditoria compartida del sandbox
        self.assertIn("STR_PARAMETRO", sql)
        self.assertEqual((args[2], args[6], args[7]), ("RECHAZADO", "El campo X debe estar entre 0 y 1.", "cor_score_vivienda"))

    def test_los_reales_leen_la_vista_real_y_la_auditoria_filtra_por_parametro(self):
        cn = FakeConn(results=[[(0,)], [], [], []])
        repo = FtpRateHomeLoanRepository(connect=lambda: cn)
        repo.get_all({"producto": "viv"}, 2, 10)
        self.assertIn("FROM ADMMPP.VW_VIV_FACTOR_AJUSTE_FTP", cn.calls[1][0])
        self.assertIn("strDescripcionProducto, strTipoTasa, numPlazo, numFactorAjusteFtpDecimal", cn.calls[1][0])
        repo.get_last_load()
        self.assertIn("AND STR_PARAMETRO = ?", cn.calls[2][0])
        self.assertEqual(cn.calls[2][1], ["factor_ajuste_ftp_vivienda"])

    def test_falla_de_la_llamada_es_repository_error(self):
        cn = FakeConn(results=[[(0,)]], fail_on="EXEC")
        with self.assertRaises(RepositoryError):
            TargetProfitabilityHomeLoanRepository(connect=lambda: cn).merge("[]", True, "ana", "f.xlsx", self.WHEN)

    def test_edicion_de_viv_014_envia_propiedades_pascal_case(self):
        cn = FakeConn(results=[[(self.WHEN,)]])
        FtpRateHomeLoanRepository(connect=lambda: cn).update_record(
            {"producto": "VIVIENDA", "tipo_tasa": "TASA_FICTICIA_FIJA", "plazo": 60}, {"factor_ajuste_ftp": __import__("decimal").Decimal("0.05")}, "beto")
        sql, args = cn.calls[0]
        self.assertEqual(sql, "EXEC ADMMPP_PR.SP_CRUD_VIV_FACTOR_AJUSTE_FTP @JSON=?, @USUARIO=?")
        self.assertEqual(json.loads(args[0]), {"CLAVE": {"Producto": "VIVIENDA", "TipoTasa": "TASA_FICTICIA_FIJA", "Plazo": 60},
                                               "CAMBIOS": {"FactorAjusteFtp": 0.05}})


if __name__ == "__main__":
    unittest.main()
