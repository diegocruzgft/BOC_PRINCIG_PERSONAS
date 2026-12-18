import os
import sys

os.environ.setdefault("RUNNER_QUIET", "1")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "backend"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:  # sin pandas instalado se usa el doble de pruebas (con pandas real no se toca)
    import pandas  # noqa: F401
except ImportError:
    import pandas_double
    pandas_double.install()

import config  # noqa: E402
from api.parameters_administration_controller import CASE_NAMES, GET_USE_CASES, LOAD_USE_CASES, SERVER_ERROR_CODES, load_error_result  # noqa: E402
from utils.errors import AppError  # noqa: E402
from infrastructure.repositories.in_memory_commercial_plant_repository import InMemoryCommercialPlantRepository  # noqa: E402
from infrastructure.repositories.in_memory_file_load_control_repository import InMemoryFileLoadControlRepository  # noqa: E402
from infrastructure.repositories.in_memory_special_segments_repository import InMemorySpecialSegmentsRepository  # noqa: E402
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


def make_repos(seed_history=False):
    """Los tres repositorios en memoria que arma dependencies.py: {special_segments, commercial_plant, file_load_control}."""
    return {config.SPECIAL_SEGMENTS: InMemorySpecialSegmentsRepository(), config.COMMERCIAL_PLANT: InMemoryCommercialPlantRepository(),
            "file_load_control": InMemoryFileLoadControlRepository(seed_history=seed_history)}


def load(repos, param_type, data, user="ana.ficticia", name="t.xlsx"):
    """Cargue por el caso de uso; el AppError de rechazo se convierte en LoadResult como lo hace el controlador (los errores de entrada o
    de configuracion se dejan subir)."""
    try:
        return LOAD_USE_CASES[param_type](repos[param_type], repos["file_load_control"]).execute(data, user, CASE_NAMES[param_type], file_name=name)
    except AppError as exc:
        if exc.code == "BAD_REQUEST" or exc.code in SERVER_ERROR_CODES:
            raise
        return load_error_result(exc)


def get_params(repos, param_type, **query):
    return GET_USE_CASES[param_type](repos[param_type], repos["file_load_control"]).execute(query)


def codes(result):
    return [e["codigo"] for e in result.errors]


def snapshot(repos, param_type):
    """Contenido completo de la tabla del parametro, en el orden de la grilla, como lista de dict."""
    import dataclasses
    repo = repos[param_type]
    rows = repo.get_all({}, 1, 10000)[0] if param_type == config.SPECIAL_SEGMENTS else repo.get_all(1, 10000)[0]
    return [dataclasses.asdict(r) for r in rows]

PC_COLS = ["CÓDIGO DEL COMERCIAL", "USUARIO COMERCIAL ORIGINADOR", "ZONA COMERCIAL"]


def pc_row(codigo="COM001", usuario="usuario.ficticio1", zona="ZONA_NORTE"):
    return [codigo, usuario, zona]


def read_xlsx(data):
    from utils.xlsx_reader import read_rows
    return read_rows(data)
