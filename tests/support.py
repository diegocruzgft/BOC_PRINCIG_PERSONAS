import dataclasses
import os
import sys

os.environ.setdefault("RUNNER_QUIET", "1")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "backend"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from infrastructure.repositories.in_memory_opex_home_loan_repository import InMemoryOpexHomeLoanRepository  # noqa: E402
from api.home_loan_params_controller import LOAD_USE_CASES  # noqa: E402
from xlsx_writer import build_xlsx  # noqa: E402

COLS = ["Segmento", "Línea", "Rango_plazo_inferior", "Rango_monto_inferior", "OPEX_EA"]
FIXTURES = os.path.join(ROOT, "tests", "fixtures")


def row(seg="SEG_FICTICIO_A", lin="LINEA_FICTICIA_1", plazo=60, monto=0, opex=5.0):
    return [seg, lin, plazo, monto, opex]


def xlsx(rows, header=COLS):
    return build_xlsx([header] + rows)


def fixture(name):
    with open(os.path.join(FIXTURES, name), "rb") as fh:
        return fh.read()


def load(repo, data, user="ana.ficticia", name="t.xlsx", param_type="opex_vivienda"):
    return LOAD_USE_CASES[param_type](repo).execute(data, name, user)


def codes(result):
    return [e["codigo"] for e in result.errors]


def snapshot(repo):
    return repo.get_all({}, 1, 10000)[0]


def snapshot_dicts(repo):
    """Filas de la tabla como dict atributo -> valor (las pruebas de la Ola 2 comparan por nombre de campo)."""
    return [dataclasses.asdict(r) for r in snapshot(repo)]
