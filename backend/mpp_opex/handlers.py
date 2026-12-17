"""Logica de los 3 endpoints, independiente del servidor (Azure Functions o runner local).
Cada funcion devuelve (status_http, dict_json). Solo lectura salvo load_params; no hay endpoints de editar ni borrar."""
import base64
import binascii
import json
from email.parser import BytesParser
from email import policy

from . import config
from .query_use_cases import InvalidRequest
from .registry import AUDIT_USE_CASES, GET_USE_CASES, LOAD_USE_CASES
from .specs import SPECS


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


def get_audit(repo, query):
    try:
        return 200, AUDIT_USE_CASES[_param_type(query)](repo).execute(query)
    except InvalidRequest as exc:
        return 400, {"error": str(exc)}


def get_meta():
    """Solo sandbox (GET /sandbox/meta): describe cada tipo de parametro para que la pantalla genere grilla y filtros."""
    return 200, [{"paramType": s.param_type, "hu": s.hu, "titulo": s.title, "editable": list(s.editable),
                  "columnas": [{"campo": c.field, "titulo": c.title, "tipo": c.kind, "filtro": c.filter, "llave": c.key}
                               for c in s.columns]} for s in SPECS.values()]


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
    result = LOAD_USE_CASES[pt](repo).execute(data, name, user)
    return (200 if result.ok else 422), result.to_dict()
