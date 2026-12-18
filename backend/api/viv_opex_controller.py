"""Controlador (capa API) de los endpoints get-params, load-params y get-audit, independiente del servidor (blueprint de Azure
Functions o runner local). Solo traduce HTTP <-> caso de uso: no tiene reglas de negocio ni SQL. Cada funcion devuelve (status_http,
dict_json). Solo lectura salvo load_params; no hay endpoints de editar ni borrar. OPEX Vivienda (VIV_018) solo tiene get-params y
load-params (LoadVivOpexUseCase, plantilla: todo error es un AppError que aqui se traduce a HTTP); no tiene get-audit porque la HU no
exige auditoria. get-audit existe solo para RP Actual (VIV_020). El repositorio se inyecta desde dependencies.py."""
import base64
import binascii
import json
from email.parser import BytesParser
from email import policy

import config
from application.use_cases.get_current_weighted_profitability_home_loan_audit_use_case import GetCurrentWeightedProfitabilityHomeLoanAuditUseCase
from application.use_cases.get_current_weighted_profitability_home_loan_params_use_case import GetCurrentWeightedProfitabilityHomeLoanParamsUseCase
from application.use_cases.get_viv_opex_params_use_case import GetVivOpexParamsUseCase, iso
from application.use_cases.load_current_weighted_profitability_home_loan_params_use_case import LoadCurrentWeightedProfitabilityHomeLoanParamsUseCase
from application.use_cases.load_viv_opex_use_case import LoadVivOpexUseCase
from domain.exceptions import InvalidRequest
from utils.errors import AppError
from utils.time import get_current_date

# Tipo de parametro (?paramType=) -> caso de uso. En el real, el equivalente es el registro de tipos del backend.
LOAD_USE_CASES = {config.PARAM_TYPE: LoadVivOpexUseCase,
                  config.CWP_PARAM_TYPE: LoadCurrentWeightedProfitabilityHomeLoanParamsUseCase}
GET_USE_CASES = {config.PARAM_TYPE: GetVivOpexParamsUseCase,
                 config.CWP_PARAM_TYPE: GetCurrentWeightedProfitabilityHomeLoanParamsUseCase}
AUDIT_USE_CASES = {config.CWP_PARAM_TYPE: GetCurrentWeightedProfitabilityHomeLoanAuditUseCase}
CASE_NAMES = {config.PARAM_TYPE: "Opex Vivienda"}   # case_name que recibe el caso de uso de cargue de plantilla
SERVER_ERROR_CODES = ("CONFIG_ERROR", "DB_WRITE_ERROR", "UNEXPECTED_ERROR", "INTERNAL_ERROR")
DUP_PREFIX = "El registro que intenta cargar ya existe para la llave "   # S0 v2: el texto completo lo arma el SP


def _repo(repo, pt):
    """`repo` es un repositorio unico (compatible con el piloto) o un dict {paramType: repositorio} (dependencies.build_repositories)."""
    return repo[pt] if isinstance(repo, dict) else repo


def _param_type(query):
    pt = query.get("paramType")
    if pt not in LOAD_USE_CASES:
        raise InvalidRequest("paramType no soportado: %r (soportado: %s)" % (pt, ", ".join(LOAD_USE_CASES)))
    return pt


def get_params(repo, query):
    try:
        pt = _param_type(query)
        return 200, GET_USE_CASES[pt](_repo(repo, pt)).execute(query)
    except InvalidRequest as exc:
        return 400, {"error": str(exc)}


def get_audit(repo, query):
    try:
        pt = _param_type(query)
        if pt not in AUDIT_USE_CASES:
            raise InvalidRequest("get-audit no esta disponible para %r" % pt)
        return 200, AUDIT_USE_CASES[pt](_repo(repo, pt)).execute(query)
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
        max_bytes = int(config.env("MAX_UPLOAD_BYTES", str(10 * 1024 * 1024)))
        if len(body) > max_bytes:
            return 413, {"error": "El archivo supera el maximo de %d bytes del sandbox" % max_bytes}
        name, data = parse_upload(headers.get("content-type"), body)
        if not data:
            raise InvalidRequest("El archivo esta vacio")
    except InvalidRequest as exc:
        return 400, {"error": str(exc)}
    user = headers.get("x-usuario") or config.env("SANDBOX_DEFAULT_USER", "usuario.ficticio")
    if pt == config.PARAM_TYPE:
        return _load_viv_opex(_repo(repo, pt), pt, data, user)
    result = LOAD_USE_CASES[pt](_repo(repo, pt)).execute(data, name, user)
    return (200 if result.ok else 422), result.to_dict()


def _load_viv_opex(repo, pt, data, user):
    processed_at = get_current_date()
    try:
        loaded = LOAD_USE_CASES[pt](repo).execute(data, user, CASE_NAMES[pt])
    except AppError as exc:
        if exc.code == "BAD_REQUEST":
            return 400, {"error": exc.message, "codigo": exc.code}
        if exc.code in SERVER_ERROR_CODES:  # la base no se modifico
            return 500, {"error": exc.message, "codigo": exc.code}
        return 422, load_error_result(exc)  # archivo rechazado: lectura, estructura, fila o mensaje del SP
    return 200, {"ok": True, "registros_cargados": loaded, "errores": [], "fecha_hora": iso(processed_at)}


def load_error_result(exc):
    """AppError del caso de uso de cargue -> respuesta de rechazo con el contrato de la API (errores[{codigo, mensaje, fila, columna}])."""
    details = exc.details or {}
    if details.get("source") == "stored_procedure":
        code = "LLAVE_DUPLICADA" if (exc.message or "").startswith(DUP_PREFIX) else "VALIDACION_SP"
    else:
        code = {"PARSE_ERROR": "ESTRUCTURA_INVALIDA"}.get(exc.code, exc.code)
    error = {"codigo": code, "mensaje": exc.message, "fila": details.get("fila_excel"), "columna": details.get("field") or details.get("column")}
    return {"ok": False, "registros_cargados": 0, "errores": [error], "fecha_hora": None}
