"""Endpoints de la Ola 4 (get-params, load-params), independientes del servidor. Devuelven (status_http, dict_json).
Solo lectura salvo load_params: no hay edicion ni borrado manual."""
from mpp_opex.handlers import parse_upload  # misma logica de multipart / JSON base64 del piloto

from . import config
from .history import DownloadHistoryUseCase, Forbidden
from .query_use_cases import InvalidRequest
from .registry import GET_USE_CASES, LOAD_USE_CASES


def _param_type(query):
    pt = query.get("paramType")
    if pt not in LOAD_USE_CASES:
        raise InvalidRequest("paramType no soportado: %r (soportado: %s)" % (pt, ", ".join(LOAD_USE_CASES)))
    return pt


def get_params(repo, query):
    try:
        return 200, GET_USE_CASES[_param_type(query)](repo).execute(query)
    except InvalidRequest as exc:
        return 400, {"error": str(exc)}


def load_params(repo, query, headers, body):
    """headers en minuscula. Usuario: X-Usuario (sandbox; en el real, Azure AD)."""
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
    result = LOAD_USE_CASES[pt](repo).execute(data, name, user)
    return (200 if result.ok else 422), result.to_dict()


def download_history(repo, query, headers):
    """GET download-history?paramType=&fechaInicio=&fechaFin=. headers en minuscula; el rol viene de X-Rol (sandbox; en el real,
    del token Azure AD). -> (status, dict). Si hay archivo, el dict trae filename/content/content_type; si no hay datos, 200 con
    {'sin_datos': True, 'mensaje'} y sin archivo."""
    try:
        return 200, DownloadHistoryUseCase(repo).execute(query, headers.get("x-rol"))
    except Forbidden as exc:
        return 403, {"error": str(exc)}
    except InvalidRequest as exc:
        return 400, {"error": str(exc)}
