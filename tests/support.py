import os
import sys

os.environ.setdefault("RUNNER_QUIET", "1")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "backend"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mpp_opex.adapters.in_memory import InMemoryOpexViviendaRepository  # noqa: E402
from mpp_opex.load_opex_vivienda_use_case import LoadOpexViviendaUseCase  # noqa: E402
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


def load(repo, data, user="ana.ficticia", name="t.xlsx"):
    return LoadOpexViviendaUseCase(repo).execute(data, name, user)


def codes(result):
    return [e["codigo"] for e in result.errors]


def snapshot(repo):
    return repo.query({}, 1, 10000)[0]
