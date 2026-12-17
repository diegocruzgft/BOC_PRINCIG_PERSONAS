import os
import sys

os.environ.setdefault("RUNNER_QUIET", "1")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "backend"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mpp_ola4.adapters.in_memory import InMemoryOla4Repository  # noqa: E402
from mpp_ola4.registry import LOAD_USE_CASES  # noqa: E402
from xlsx_writer import build_xlsx  # noqa: E402

FIXTURES = os.path.join(ROOT, "tests", "fixtures")
SSE_COLS = ["SEGMENTO ESPECIAL", "SEGMENTO", "DESTINO", "SEGURO CUOTA PROTEGIDA", "SEGURO VIVE LA VIDA",
            "TASA ESPECIAL MV", "FECHA VIGENCIA", "ESTADO"]


def sse_row(se="SEG_ESPECIAL_FICTICIO_1", sg="SEG_FICTICIO_A", d="DESTINO_FICTICIO_1", cp="SI", vv="NO", tasa=0.9, fecha="2026-12-01", estado="ACTIVO"):
    return [se, sg, d, cp, vv, tasa, fecha, estado]


def xlsx(rows, header):
    return build_xlsx([header] + rows)


def fixture(name):
    with open(os.path.join(FIXTURES, name), "rb") as fh:
        return fh.read()


def load(repo, param_type, data, user="ana.ficticia", name="t.xlsx"):
    return LOAD_USE_CASES[param_type](repo).execute(data, name, user)


def codes(result):
    return [e["codigo"] for e in result.errors]


def snapshot(repo, param_type):
    return repo.query(param_type, {}, 1, 10000)[0]

PC_COLS = ["CÓDIGO DEL COMERCIAL", "USUARIO COMERCIAL ORIGINADOR", "ZONA COMERCIAL"]


def pc_row(codigo="COM001", usuario="usuario.ficticio1", zona="ZONA_NORTE"):
    return [codigo, usuario, zona]


def read_xlsx(data):
    from mpp_opex.xlsx_reader import read_rows
    return read_rows(data)
