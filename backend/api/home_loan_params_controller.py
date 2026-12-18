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
from application.use_cases.get_opex_home_loan_params_use_case import GetOpexHomeLoanParamsUseCase
from application.use_cases.get_other_income_expenses_home_loan_params_use_case import GetOtherIncomeExpensesHomeLoanParamsUseCase
from application.use_cases.get_risk_cost_home_loan_params_use_case import GetRiskCostHomeLoanParamsUseCase
from application.use_cases.get_risk_cost_pi_home_loan_params_use_case import GetRiskCostPiHomeLoanParamsUseCase
from application.use_cases.get_target_profitability_home_loan_params_use_case import GetTargetProfitabilityHomeLoanParamsUseCase
from application.use_cases.load_adjustment_compliance_target_profitability_home_loan_params_use_case import LoadAdjustmentComplianceTargetProfitabilityHomeLoanParamsUseCase
from application.use_cases.load_ftp_rate_home_loan_params_use_case import LoadFtpRateHomeLoanParamsUseCase
from application.use_cases.load_opex_home_loan_params_use_case import LoadOpexHomeLoanParamsUseCase
from application.use_cases.load_other_income_expenses_home_loan_params_use_case import LoadOtherIncomeExpensesHomeLoanParamsUseCase
from application.use_cases.load_risk_cost_home_loan_params_use_case import LoadRiskCostHomeLoanParamsUseCase
from application.use_cases.load_risk_cost_pi_home_loan_params_use_case import LoadRiskCostPiHomeLoanParamsUseCase
from application.use_cases.load_target_profitability_home_loan_params_use_case import LoadTargetProfitabilityHomeLoanParamsUseCase
from application.use_cases.update_ftp_rate_home_loan_param_use_case import UpdateFtpRateHomeLoanParamUseCase
from domain.exceptions import InvalidRequest

# Tipo de parametro (?paramType=) -> casos de uso. En el real, el equivalente es el registro de tipos del backend
# (param_types_registry.py). Un parametro nuevo se registra anadiendo una linea aqui y en dependencies.py.
PARAM_USE_CASES = (
    # (cargue, consulta, edicion manual o None)
    (LoadOpexHomeLoanParamsUseCase, GetOpexHomeLoanParamsUseCase, None),   # VIV_018
    (LoadFtpRateHomeLoanParamsUseCase, GetFtpRateHomeLoanParamsUseCase, UpdateFtpRateHomeLoanParamUseCase),   # VIV_014
    (LoadAdjustmentComplianceTargetProfitabilityHomeLoanParamsUseCase, GetAdjustmentComplianceTargetProfitabilityHomeLoanParamsUseCase, None),   # VIV_022
    (LoadRiskCostPiHomeLoanParamsUseCase, GetRiskCostPiHomeLoanParamsUseCase, None),   # VIV_016
    (LoadRiskCostHomeLoanParamsUseCase, GetRiskCostHomeLoanParamsUseCase, None),   # VIV_015
    (LoadOtherIncomeExpensesHomeLoanParamsUseCase, GetOtherIncomeExpensesHomeLoanParamsUseCase, None),   # VIV_019
    (LoadTargetProfitabilityHomeLoanParamsUseCase, GetTargetProfitabilityHomeLoanParamsUseCase, None),   # VIV_021
)
LOAD_USE_CASES = {load.PARAM_TYPE: load for load, _, _ in PARAM_USE_CASES}
GET_USE_CASES = {load.PARAM_TYPE: get for load, get, _ in PARAM_USE_CASES}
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
        return 200, GetHomeLoanParamAuditUseCase(repos[pt]).execute(query)
    except InvalidRequest as exc:
        return 400, {"error": str(exc)}


def get_meta():
    """Solo sandbox (GET /sandbox/meta): describe cada tipo de parametro para que la pantalla genere grilla y filtros."""
    return 200, [{"paramType": pt, "hu": load.HU, "titulo": load.TITLE,
                  "editable": list(UPDATE_USE_CASES[pt].EDITABLE) if pt in UPDATE_USE_CASES else [],
                  "columnas": [{"campo": c.attr, "titulo": c.title, "tipo": c.kind, "filtro": c.filter, "llave": c.key}
                               for c in load.COLUMNS]} for pt, load in LOAD_USE_CASES.items()]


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
    result = LOAD_USE_CASES[pt](repos[pt]).execute(data, name, user)
    return (200 if result.ok else 422), result.to_dict()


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
