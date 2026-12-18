"""Controlador (capa API) de la Ola 4: get-params / load-params de Tasas segmentos especiales (TO_114) y Planta comercial (TO_116), y
get-audit con rango de fechas (TO_117). Independiente del servidor (runner local o Azure Functions). Solo traduce HTTP <-> caso de uso:
sin reglas de negocio ni SQL. Cada funcion devuelve (status_http, dict_json). Solo lectura salvo load_params.
`repos` = dict {special_segments, commercial_plant, file_load_control} armado en dependencies.py.
Las rutas son las MISMAS del real (get-params, load-params, get-audit): en el real son entradas en el despacho por paramType existente
(ver docs/CAMBIOS_POR_CAPA.md); aqui un runner propio (local_runner_ola4.py) las sirve sin chocar con las del piloto."""
import config
from api.opex_home_loan_controller import parse_upload  # misma logica de multipart / JSON base64 del piloto
from application.use_cases.get_audit_use_case import GetAuditUseCase
from application.use_cases.get_commercial_plant_use_case import GetCommercialPlantUseCase
from application.use_cases.get_special_segments_use_case import GetSpecialSegmentsUseCase
from application.use_cases.load_commercial_plant_use_case import LoadCommercialPlantUseCase
from application.use_cases.load_special_segments_use_case import LoadSpecialSegmentsUseCase
from domain.exceptions import Forbidden, InvalidRequest
from utils.errors import AppError
from utils.parameters_helpers import LoadResult, err

# Tipo de parametro (?paramType=) -> caso de uso. En el real, el equivalente es el registro de tipos del backend.
LOAD_USE_CASES = {config.SPECIAL_SEGMENTS: LoadSpecialSegmentsUseCase, config.COMMERCIAL_PLANT: LoadCommercialPlantUseCase}
CASE_NAMES = {config.SPECIAL_SEGMENTS: config.SPECIAL_SEGMENTS_NAME, config.COMMERCIAL_PLANT: config.COMMERCIAL_PLANT_NAME}
SERVER_ERROR_CODES = ("CONFIG_ERROR", "DB_WRITE_ERROR", "UNEXPECTED_ERROR", "INTERNAL_ERROR")
GET_USE_CASES = {config.SPECIAL_SEGMENTS: GetSpecialSegmentsUseCase, config.COMMERCIAL_PLANT: GetCommercialPlantUseCase}


def _param_type(query):
    pt = query.get("paramType")
    if pt not in LOAD_USE_CASES:
        raise InvalidRequest("paramType no soportado: %r (soportado: %s)" % (pt, ", ".join(LOAD_USE_CASES)))
    return pt


def load_error_result(exc):
    """AppError del caso de uso de cargue -> LoadResult de rechazo con el contrato de la API (errores[{codigo, mensaje, fila, columna}])."""
    return LoadResult(False, errors=[err(exc.code, exc.message, fila=(exc.details or {}).get("fila_excel"), columna=(exc.details or {}).get("columna"))])


def get_params(repos, query):
    try:
        pt = _param_type(query)
        return 200, GET_USE_CASES[pt](repos[pt], repos["file_load_control"]).execute(query)
    except InvalidRequest as exc:
        return 400, {"error": str(exc)}


def load_params(repos, query, headers, body):
    """headers: dict con claves en minuscula. El usuario viene de X-Usuario (sandbox; en el real seria Azure AD)."""
    try:
        pt = _param_type(query)
        max_bytes = int(config.env("MAX_UPLOAD_BYTES", str(10 * 1024 * 1024)))
        if len(body) > max_bytes:
            return 413, {"error": "El archivo supera el maximo de %d bytes del sandbox" % max_bytes}
        name, data = parse_upload(headers.get("content-type"), body)
        if not data:
            raise InvalidRequest("El archivo esta vacio")
    except InvalidRequest as exc:
        return 400, {"error": str(exc)}
    user = headers.get("x-usuario") or config.env("SANDBOX_DEFAULT_USER", "usuario.ficticio")
    try:
        result = LOAD_USE_CASES[pt](repos[pt], repos["file_load_control"]).execute(data, user, CASE_NAMES[pt], file_name=name)
    except AppError as exc:
        if exc.code == "BAD_REQUEST" or exc.code in SERVER_ERROR_CODES:
            return (400 if exc.code == "BAD_REQUEST" else 500), {"error": exc.message, "codigo": exc.code}
        return 422, load_error_result(exc).to_dict()  # archivo rechazado: lectura, estructura, fila o mensaje del SP
    return (200 if result.ok else 422), result.to_dict()


def get_audit(repos, query, headers):
    """GET get-audit?paramType=&fechaInicio=&fechaFin=. headers en minuscula; el rol viene de X-Rol (sandbox; en el real, del token
    Azure AD). -> (status, dict). Si hay archivo, el dict trae filename/content/content_type; si no hay datos, 200 con
    {'sin_datos': True, 'mensaje'} y sin archivo."""
    try:
        return 200, GetAuditUseCase(repos["file_load_control"]).execute(query, headers.get("x-rol"))
    except Forbidden as exc:
        return 403, {"error": str(exc)}
    except InvalidRequest as exc:
        return 400, {"error": str(exc)}
