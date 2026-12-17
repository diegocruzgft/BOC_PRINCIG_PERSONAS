"""Endpoints de las tablas administrables, independientes del servidor (Azure Functions o runner local).
Cada funcion devuelve (status_http, dict_json). Rutas (patron save/update/delete PersonalParameter del molde):
  GET    /api/admin/get-table?table=&page=&descripcion=[&estado=]
  GET    /api/admin/get-catalog?table=            (catalogo para otros parametros, p. ej. catalog_father)
  GET    /api/admin/get-audit?table=&page=
  POST   /api/admin/save-record?table=            cuerpo JSON {descripcion[, estado]}   (crear; el ID es automatico)
  PUT    /api/admin/save-record?table=&id=        cuerpo JSON                            (editar)
  DELETE /api/admin/delete-record?table=&id=      (solo tablas con borrado; las demas responden 405)"""
import json

from . import config
from .domain import AdminError
from .use_cases import AdminTableUseCases

PREFIX = "/api/admin/"


def _uc(repos, query):
    key = query.get("table")
    if key not in config.TABLES or key not in repos:
        raise AdminError(400, "TABLA_NO_SOPORTADA", "table no soportado: %r (soportado: %s)" % (key, ", ".join(config.TABLES)))
    return AdminTableUseCases(config.TABLES[key], repos[key])


def _body(raw):
    try:
        return json.loads(raw.decode("utf-8")) if raw else None
    except (ValueError, UnicodeDecodeError):
        raise AdminError(400, "CUERPO_INVALIDO", "El cuerpo no es un JSON valido")


def handle(repos, method, route, query, headers, body):
    """route: segmento tras /api/admin/. -> (status, dict)."""
    user = (headers or {}).get("x-usuario") or config.env("SANDBOX_DEFAULT_USER", "usuario.ficticio")
    try:
        uc = _uc(repos, query)
        if route == "get-table" and method == "GET":
            return 200, uc.list(query)
        if route == "get-catalog" and method == "GET":
            return 200, uc.catalog()
        if route == "get-audit" and method == "GET":
            return 200, uc.audit(query)
        if route == "save-record" and method == "POST":
            return 201, uc.create(_body(body), user)
        if route == "save-record" and method == "PUT":
            return 200, uc.update(query.get("id"), _body(body), user)
        if route == "delete-record" and method == "DELETE":
            return 200, uc.delete(query.get("id"), user)
        return 405, {"error": "Operacion no permitida: %s %s" % (method, route), "codigo": "METODO_NO_PERMITIDO"}
    except AdminError as exc:
        return exc.status, exc.to_dict()


def dispatch(repos, method, path, query, headers, body):
    """Para el runner: None si la ruta no es de administracion."""
    if not path.startswith(PREFIX):
        return None
    return handle(repos, method, path[len(PREFIX):], query, headers, body)
