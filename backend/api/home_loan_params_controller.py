"""Controlador (capa API) de los endpoints de los parametros de Vivienda (get-params, load-params, get-audit y, solo VIV_014,
update-param), independiente del servidor (blueprint de Azure Functions o runner local). Un solo controlador atiende todos los
tipos de parametro porque el contrato HTTP lo elige con ?paramType= (contrato existente, no cambia). Solo traduce HTTP <-> caso
de uso: no tiene reglas de negocio ni SQL. Cada funcion devuelve (status_http, dict_json).
No hay endpoints de crear ni borrar a mano. Los repositorios (uno por tipo) se inyectan desde dependencies.py como dict
paramType -> repositorio."""
import base64
import binascii
import json
from email.parser import BytesParser
from email import policy

import config
from application.use_cases.get_adjustment_compliance_target_profitability_home_loan_params_use_case import GetAdjustmentComplianceTargetProfitabilityHomeLoanParamsUseCase
from application.use_cases.get_ftp_rate_home_loan_params_use_case import GetFtpRateHomeLoanParamsUseCase
from application.use_cases.get_home_loan_param_audit_use_case import GetHomeLoanParamAuditUseCase
from application.use_cases.get_viv_opex_params_use_case import GetVivOpexParamsUseCase, iso
from application.use_cases.get_other_income_expenses_home_loan_params_use_case import GetOtherIncomeExpensesHomeLoanParamsUseCase
from application.use_cases.get_risk_cost_home_loan_params_use_case import GetRiskCostHomeLoanParamsUseCase
from application.use_cases.get_risk_cost_pi_home_loan_params_use_case import GetRiskCostPiHomeLoanParamsUseCase
from application.use_cases.get_target_profitability_home_loan_params_use_case import GetTargetProfitabilityHomeLoanParamsUseCase
from application.use_cases.load_adjustment_compliance_target_profitability_home_loan_params_use_case import LoadAdjustmentComplianceTargetProfitabilityHomeLoanParamsUseCase
from application.use_cases.load_ftp_rate_home_loan_params_use_case import LoadFtpRateHomeLoanParamsUseCase
from application.use_cases.load_viv_opex_use_case import LoadVivOpexUseCase
from application.use_cases.load_other_income_expenses_home_loan_params_use_case import LoadOtherIncomeExpensesHomeLoanParamsUseCase
from application.use_cases.load_risk_cost_home_loan_params_use_case import LoadRiskCostHomeLoanParamsUseCase
from application.use_cases.load_risk_cost_pi_home_loan_params_use_case import LoadRiskCostPiHomeLoanParamsUseCase
from application.use_cases.load_target_profitability_home_loan_params_use_case import LoadTargetProfitabilityHomeLoanParamsUseCase
from application.use_cases.update_ftp_rate_home_loan_param_use_case import UpdateFtpRateHomeLoanParamUseCase
from domain.exceptions import InvalidRequest
from utils.errors import AppError
from utils.time import get_current_date

# Tipo de parametro (?paramType=) -> casos de uso. En el real, el equivalente es el registro de tipos del backend
# (param_types_registry.py). Un parametro nuevo se registra anadiendo una linea aqui y en dependencies.py.
PARAM_USE_CASES = (
    # (cargue, consulta, edicion manual o None)
    (LoadFtpRateHomeLoanParamsUseCase, GetFtpRateHomeLoanParamsUseCase, UpdateFtpRateHomeLoanParamUseCase),   # VIV_014
    (LoadAdjustmentComplianceTargetProfitabilityHomeLoanParamsUseCase, GetAdjustmentComplianceTargetProfitabilityHomeLoanParamsUseCase, None),   # VIV_022
    (LoadRiskCostPiHomeLoanParamsUseCase, GetRiskCostPiHomeLoanParamsUseCase, None),   # VIV_016
    (LoadRiskCostHomeLoanParamsUseCase, GetRiskCostHomeLoanParamsUseCase, None),   # VIV_015
    (LoadOtherIncomeExpensesHomeLoanParamsUseCase, GetOtherIncomeExpensesHomeLoanParamsUseCase, None),   # VIV_019
    (LoadTargetProfitabilityHomeLoanParamsUseCase, GetTargetProfitabilityHomeLoanParamsUseCase, None),   # VIV_021
)
# VIV_018 (OPEX) va por la plantilla de cargue: LoadVivOpexUseCase (execute(file_bytes, user, case_name), todo error es un AppError que
# load_params traduce a HTTP) y GetVivOpexParamsUseCase. No tiene COLUMNS ni auditoria; los demas tipos siguen con su LoadResult.
OPEX = config.PARAM_TYPE
OPEX_CASE_NAME = "Opex Vivienda"
OPEX_META = {"paramType": OPEX, "hu": "VIV_018", "titulo": "OPEX Vivienda", "editable": [], "columnas": [
    {"campo": "segmento", "titulo": "Segmento", "tipo": "catalog", "filtro": True, "llave": True},
    {"campo": "linea", "titulo": "Línea", "tipo": "catalog", "filtro": True, "llave": True},
    {"campo": "rango_plazo_inferior", "titulo": "Rango plazo inferior", "tipo": "int", "filtro": True, "llave": True},
    {"campo": "rango_monto_inferior", "titulo": "Rango monto inferior", "tipo": "int", "filtro": True, "llave": True},
    {"campo": "opex_ea", "titulo": "OPEX EA (%)", "tipo": "pct_points", "filtro": False, "llave": False}]}
SERVER_ERROR_CODES = ("CONFIG_ERROR", "DB_WRITE_ERROR", "UNEXPECTED_ERROR", "INTERNAL_ERROR")
DUP_PREFIX = "El registro que intenta cargar ya existe para la llave "   # S0 v2: el texto completo lo arma el SP
LOAD_USE_CASES = {OPEX: LoadVivOpexUseCase, **{load.PARAM_TYPE: load for load, _, _ in PARAM_USE_CASES}}
GET_USE_CASES = {OPEX: GetVivOpexParamsUseCase, **{load.PARAM_TYPE: get for load, get, _ in PARAM_USE_CASES}}
UPDATE_USE_CASES = {load.PARAM_TYPE: upd for load, _, upd in PARAM_USE_CASES if upd}


def _param_type(query):
    pt = query.get("paramType")
    if pt not in LOAD_USE_CASES:
        raise InvalidRequest("paramType no soportado: %r (soportado: %s)" % (pt, ", ".join(LOAD_USE_CASES)))
    return pt


def get_params(repos, query):
    try:
        pt = _param_type(query)
        return 200, GET_USE_CASES[pt](repos[pt]).execute(query)
    except InvalidRequest as exc:
        return 400, {"error": str(exc)}


def get_audit(repos, query):
    try:
        pt = _param_type(query)
        if pt == OPEX:  # la HU VIV_018 no exige auditar el cargue: no hay auditoria ni historico de OPEX
            raise InvalidRequest("paramType no soportado para auditoria: %r" % pt)
        return 200, GetHomeLoanParamAuditUseCase(repos[pt]).execute(query)
    except InvalidRequest as exc:
        return 400, {"error": str(exc)}


def get_meta():
    """Solo sandbox (GET /sandbox/meta): describe cada tipo de parametro para que la pantalla genere grilla y filtros."""
    return 200, [OPEX_META] + [{"paramType": pt, "hu": load.HU, "titulo": load.TITLE,
                                "editable": list(UPDATE_USE_CASES[pt].EDITABLE) if pt in UPDATE_USE_CASES else [],
                                "columnas": [{"campo": c.attr, "titulo": c.title, "tipo": c.kind, "filtro": c.filter, "llave": c.key}
                                             for c in load.COLUMNS]} for pt, load in LOAD_USE_CASES.items() if pt != OPEX]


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
    if pt == OPEX:
        return _load_opex(repos[pt], data, user)
    result = LOAD_USE_CASES[pt](repos[pt]).execute(data, name, user)
    return (200 if result.ok else 422), result.to_dict()


def _load_opex(repo, data, user):
    """load-params de OPEX: LoadVivOpexUseCase (plantilla de cargue); su AppError se traduce a HTTP (400 entrada, 500 infraestructura, 422 archivo rechazado)."""
    processed_at = get_current_date()
    try:
        totals = LOAD_USE_CASES[OPEX](repo).execute(data, user, OPEX_CASE_NAME)
    except AppError as exc:
        if exc.code == "BAD_REQUEST":
            return 400, {"error": exc.message, "codigo": exc.code}
        if exc.code in SERVER_ERROR_CODES:  # la base no se modifico
            return 500, {"error": exc.message, "codigo": exc.code}
        return 422, load_error_result(exc)
    loaded = totals["afectados"] if isinstance(totals, dict) else totals
    return 200, {"ok": True, "registros_cargados": loaded, "errores": [], "fecha_hora": iso(processed_at)}


def load_error_result(exc):
    """AppError del caso de uso de cargue -> respuesta de rechazo con el contrato de la API (errores[{codigo, mensaje, fila, columna}])."""
    details = exc.details or {}
    if details.get("procedure") or details.get("source") == "stored_procedure":
        code = "LLAVE_DUPLICADA" if (exc.message or "").startswith(DUP_PREFIX) else "VALIDACION_SP"
    else:
        code = {"PARSE_ERROR": "ESTRUCTURA_INVALIDA"}.get(exc.code, exc.code)
    error = {"codigo": code, "mensaje": exc.message, "fila": details.get("fila_excel"), "columna": details.get("field") or details.get("column")}
    return {"ok": False, "registros_cargados": 0, "errores": [error], "fecha_hora": None}


def update_param(repos, query, headers, body):
    """PUT update-param: edicion manual de UN registro existente. Cuerpo JSON {"clave": {...}, "cambios": {...}}.
    Solo para parametros con edicion manual (VIV_014); el resto responde 405. No hay endpoints de crear ni borrar a mano."""
    try:
        pt = _param_type(query)
        try:
            doc = json.loads(body.decode("utf-8"))
            key, changes = doc["clave"], doc["cambios"]
        except (ValueError, KeyError, TypeError, AttributeError):
            raise InvalidRequest('JSON invalido: se espera {"clave": {...}, "cambios": {...}}')
    except InvalidRequest as exc:
        return 400, {"error": str(exc)}
    if pt not in UPDATE_USE_CASES:
        return 405, {"error": "Este parametro no permite edicion manual: se actualiza solo con un nuevo Excel"}
    user = headers.get("x-usuario") or config.env("SANDBOX_DEFAULT_USER", "usuario.ficticio")
    return UPDATE_USE_CASES[pt](repos[pt]).execute(key, changes, user)
