"""Controlador (capa API) de los endpoints (get-params, load-params, get-audit, save-param), independiente del servidor (blueprint de Azure Functions o runner local).
Solo traduce HTTP <-> caso de uso: no tiene reglas de negocio ni SQL. Cada funcion devuelve (status_http, dict_json).
Solo lectura salvo load_params y save_param (TO_113); no hay endpoints de editar ni borrar. El repositorio se inyecta desde dependencies.py."""
import base64
import binascii
import json
from email.parser import BytesParser
from email import policy

import config
from application.use_cases.get_current_deposits_percentage_av_use_case import GetCurrentDepositsPercentageAvUseCase
from application.use_cases.get_special_segments_params_use_case import GetSpecialSegmentsCatalogUseCase, GetSpecialSegmentsParamsUseCase
from application.use_cases.save_current_deposits_percentage_av_use_case import SaveCurrentDepositsPercentageAvUseCase
from application.use_cases.get_opex_home_loan_audit_use_case import GetOpexHomeLoanAuditUseCase
from application.use_cases.get_opex_home_loan_params_use_case import GetOpexHomeLoanParamsUseCase
from application.use_cases.load_opex_home_loan_params_use_case import LoadOpexHomeLoanParamsUseCase
from domain.exceptions import InvalidRequest

# Tipo de parametro (?paramType=) -> caso de uso. En el real, el equivalente es el registro de tipos del backend.
LOAD_USE_CASES = {config.PARAM_TYPE: LoadOpexHomeLoanParamsUseCase}
GET_USE_CASES = {config.PARAM_TYPE: GetOpexHomeLoanParamsUseCase,
                 config.DEPOSITS_PARAM_TYPE: GetCurrentDepositsPercentageAvUseCase,
                 config.SPECIAL_SEGMENTS_PARAM_TYPE: GetSpecialSegmentsParamsUseCase,
                 config.SPECIAL_SEGMENTS_CATALOG_TYPE: GetSpecialSegmentsCatalogUseCase}
SAVE_USE_CASES = {config.DEPOSITS_PARAM_TYPE: SaveCurrentDepositsPercentageAvUseCase}  # valor unico: guardado manual (no hay cargue Excel)
AUDIT_USE_CASES = {config.PARAM_TYPE: GetOpexHomeLoanAuditUseCase}


def _param_type(query, registry=None):
    registry = LOAD_USE_CASES if registry is None else registry
    pt = query.get("paramType")
    if pt not in registry:
        raise InvalidRequest("paramType no soportado: %r (soportado: %s)" % (pt, ", ".join(registry)))
    return pt


def _repo_for(repos, pt):
    """`repos` es un dict {serviceType: repositorio} (dependencies.build_repositories) o, por compatibilidad con el piloto,
    un solo repositorio de OPEX Vivienda."""
    if not isinstance(repos, dict):
        repos = {config.PARAM_TYPE: repos}
    if pt not in repos:
        raise InvalidRequest("No hay repositorio configurado para %r" % pt)
    return repos[pt]


def get_params(repo, query):
    try:
        pt = _param_type(query, GET_USE_CASES)
        return 200, GET_USE_CASES[pt](_repo_for(repo, pt)).execute(query)
    except InvalidRequest as exc:
        return 400, {"error": str(exc)}


def get_audit(repo, query):
    try:
        pt = _param_type(query, AUDIT_USE_CASES)
        return 200, AUDIT_USE_CASES[pt](_repo_for(repo, pt)).execute(query)
    except InvalidRequest as exc:
        return 400, {"error": str(exc)}


def save_param(repo, query, headers, body):
    """Guardado manual de un parametro de valor unico (TO_113). Cuerpo JSON {"valor": ...}."""
    try:
        pt = _param_type(query, SAVE_USE_CASES)
        try:
            doc = json.loads(body.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            raise InvalidRequest("JSON invalido: se espera {\"valor\": <numero>}")
        user = headers.get("x-usuario") or config.env("SANDBOX_DEFAULT_USER", "usuario.ficticio")
        return SAVE_USE_CASES[pt](_repo_for(repo, pt)).execute(doc, user)
    except InvalidRequest as exc:
        return 400, {"error": str(exc)}


def parse_upload(content_type, body):
    """-> (nombre, bytes). Acepta multipart/form-data (campo 'file'), JSON {fileName, contentBase64} o bytes crudos."""
    ct = (content_type or "").lower()
    if ct.startswith("multipart/form-data"):
        msg = BytesParser(policy=policy.default).parsebytes(b"Content-Type: " + content_type.encode() + b"\r\n\r\n" + body)
        for part in msg.iter_parts():
            if part.get_filename() or part.get_param("name", header="content-disposition") == "file":
                return part.get_filename() or "archivo.xlsx", part.get_payload(decode=True) or b""
        raise InvalidRequest("El cuerpo multipart no trae el campo 'file'")
    if ct.startswith("application/json"):
        try:
            doc = json.loads(body.decode("utf-8"))
            return doc.get("fileName") or "archivo.xlsx", base64.b64decode(doc["contentBase64"], validate=True)
        except (ValueError, KeyError, TypeError, binascii.Error, AttributeError):
            raise InvalidRequest("JSON invalido: se espera {fileName, contentBase64}")
    return "archivo.xlsx", body


def load_params(repo, query, headers, body):
    """headers: dict con claves en minuscula. El usuario viene de X-Usuario (sandbox; en el real seria Azure AD)."""
    try:
        pt = _param_type(query)
        repo = _repo_for(repo, pt)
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
