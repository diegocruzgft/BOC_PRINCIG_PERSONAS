"""Estandar MPP de nombres: todo objeto de db/sql mide <= 30 caracteres, las vistas no llevan TOP ni ORDER BY, y los nombres que usan
los repositorios (vista, SP, auditoria, columnas fisicas) existen en el SQL. Sin SQL Server: se revisa el texto de los scripts."""
import glob
import os
import re
import sys
import unittest

import support as s
import config
from dependencies import REPOSITORIES

SQL_DIR = os.path.join(s.ROOT, "db", "sql")


def read_sql():
    out = {}
    for f in sorted(glob.glob(os.path.join(SQL_DIR, "*.sql"))):
        with open(f, encoding="utf-8") as fh:
            out[os.path.basename(f)] = re.sub(r"--.*", "", fh.read())
    return out


class SqlNamesTest(unittest.TestCase):
    def test_todos_los_nombres_miden_30_o_menos(self):
        names = set()
        for text in read_sql().values():
            for m in re.finditer(r"\b(?:ADMMPP(?:_PR)?\.)?((?:TBL|VW|SP|PK|UQ|DF|CK|FK|IX)_[A-Z0-9_]+|(?:STR|NUM|DTM|LOB|BIN|TST|BLN)_[A-Z0-9_]+)\b", text):
                names.add(m.group(1))
        self.assertGreater(len(names), 20)
        self.assertEqual([n for n in sorted(names) if len(n) > 30], [])

    def test_vistas_sin_top_ni_order_by(self):
        for name, text in read_sql().items():
            for view in re.findall(r"CREATE OR ALTER VIEW .*?;", text, re.S):
                self.assertNotRegex(view, r"\bTOP\b|ORDER BY", name)
                # las vistas REALES de VIV_014/015/016 estan en ADMMPP (referencia); las nuevas, en ADMMPP_PR
                self.assertIn("ADMMPP.VW_" if name.startswith("20_replica_real") else "ADMMPP_PR.VW_", view)

    def test_objetos_de_cada_repositorio_existen_en_el_sql(self):
        sql = "\n".join(read_sql().values())
        for repo, _ in REPOSITORIES:
            view = config.VIEWS_BY_PARAM_TYPE[repo.PARAM_TYPE]
            objs = [o for o in (view, repo.SP_MERGE, repo.SP_REJECT, repo.AUDIT_TABLE, repo.SP_UPDATE) if o]
            if repo.SP_SPEC is not None:
                objs += [repo.TABLE] + [f.tcol for f in repo.SP_SPEC.fields]
            for obj in objs:
                self.assertIn(obj.split(".")[-1], sql, (repo.PARAM_TYPE, obj))
            for col, _attr in repo._COLUMNS:
                self.assertIn(col, sql, (repo.PARAM_TYPE, col))
            for obj in (repo.SP_MERGE, repo.SP_REJECT):
                if obj:
                    self.assertLessEqual(len(obj.split(".")[1]), 30, obj)

    def test_sql_de_la_ola_2_esta_al_dia_con_el_codigo(self):
        """El SQL de db/sql (10, 21-26, 98) es el que genera tools/generar_sql.py desde las clases del backend: no se desalinean."""
        sys.path.insert(0, os.path.join(s.ROOT, "tools"))
        import generar_sql
        for name, text in generar_sql.generate().items():
            with open(os.path.join(SQL_DIR, name), encoding="utf-8") as fh:
                self.assertEqual(fh.read(), text, name)

    def test_sp_de_la_ola_2_ya_no_estan_marcados_por_alinear(self):
        """Los SP de VIV_014 a VIV_022 siguen el patron del SP real: ninguno lleva la marca 'por alinear'. Solo VIV_018 (archivos 05 y 06),
        que alinea el piloto en su propia rama, conserva la marca hasta integrarse."""
        for f in sorted(os.listdir(SQL_DIR)):
            with open(os.path.join(SQL_DIR, f), encoding="utf-8") as fh:
                text = fh.read()
            if "CREATE OR ALTER PROCEDURE" in text and not f.startswith(("05_", "06_")):
                self.assertNotIn("por alinear", text, f)


if __name__ == "__main__":
    unittest.main()
