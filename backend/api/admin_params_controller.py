"""Controlador (capa API) de los endpoints de las tablas administrables, independiente del servidor (blueprint de Azure
Functions o runner local). Solo traduce HTTP <-> caso de uso: sin reglas de negocio ni SQL. Cada funcion devuelve
(status_http, dict_json). Rutas (patron save/update/delete PersonalParameter del molde):
  GET    /api/admin/get-table?table=&page=&descripcion=[&estado=]
  GET    /api/admin/get-catalog?table=            (catalogo para otros parametros, p. ej. catalog_father)
  GET    /api/admin/get-audit?table=&page=
  POST   /api/admin/save-record?table=            cuerpo JSON {descripcion[, estado]}   (crear; el ID es automatico)
  PUT    /api/admin/save-record?table=&id=        cuerpo JSON                            (editar)
  DELETE /api/admin/delete-record?table=&id=      (solo tablas con borrado; las demas responden 405)
Los repositorios (uno por tabla) se inyectan desde dependencies.py."""
import json

import config
from application.use_cases.delete_entity_param_use_case import DeleteEntityParamUseCase
from application.use_cases.get_entity_param_audit_use_case import GetEntityParamAuditUseCase
from application.use_cases.get_entity_param_catalog_use_case import GetEntityParamCatalogUseCase
from application.use_cases.get_entity_params_use_case import GetEntityParamsUseCase
from application.use_cases.save_entity_param_use_case import SaveEntityParamUseCase
from domain.exceptions import BusinessRuleError

PREFIX = "/api/admin/"
# codigo estable del error de negocio -> estado HTTP (lo no listado es 400)
HTTP_STATUS = {"NO_ENCONTRADO": 404, "DUPLICADO": 409, "EN_USO": 409, "SIN_BORRADO": 405}


def _body(raw):
    try:
        return json.loads(raw.decode("utf-8")) if raw else None
    except (ValueError, UnicodeDecodeError):
        raise BusinessRuleError("CUERPO_INVALIDO", "El cuerpo no es un JSON valido")


def handle(repos, method, route, query, headers, body):
    """route: segmento tras /api/admin/. -> (status, dict)."""
    user = (headers or {}).get("x-usuario") or config.env("SANDBOX_DEFAULT_USER", "usuario.ficticio")
    try:
        key = query.get("table")
        if key not in config.ADMIN_PARAMETERS or key not in repos:
            raise BusinessRuleError("TABLA_NO_SOPORTADA", "table no soportado: %r (soportado: %s)" % (key, ", ".join(config.ADMIN_PARAMETERS)))
        spec, repo = config.ADMIN_PARAMETERS[key], repos[key]
        if route == "get-table" and method == "GET":
            return 200, GetEntityParamsUseCase(repo, spec).execute(query)
        if route == "get-catalog" and method == "GET":
            return 200, GetEntityParamCatalogUseCase(repo, spec).execute()
        if route == "get-audit" and method == "GET":
            return 200, GetEntityParamAuditUseCase(repo, spec).execute(query)
        if route == "save-record" and method == "POST":
            return 201, SaveEntityParamUseCase(repo, spec).execute(_body(body), user)
        if route == "save-record" and method == "PUT":
            if not (query.get("id") or "").strip():
                raise BusinessRuleError("ID_INVALIDO", "El ID debe ser un entero positivo", "id")
            return 200, SaveEntityParamUseCase(repo, spec).execute(_body(body), user, query.get("id"))
        if route == "delete-record" and method == "DELETE":
            return 200, DeleteEntityParamUseCase(repo, spec).execute(query.get("id"), user)
        return 405, {"error": "Operacion no permitida: %s %s" % (method, route), "codigo": "METODO_NO_PERMITIDO"}
    except BusinessRuleError as exc:
        return HTTP_STATUS.get(exc.code, 400), exc.to_dict()


def dispatch(repos, method, path, query, headers, body):
    """Para el runner: None si la ruta no es de administracion."""
    if not path.startswith(PREFIX):
        return None
    return handle(repos, method, path[len(PREFIX):], query, headers, body)
