"""Azure Functions (modelo v2 de Python). ESCRITO Y NO EJECUTADO: no hay Azure Functions Core Tools en el entorno.
Es un envoltorio delgado sobre mpp_opex.handlers. En el real el nivel de autorizacion es ANONYMOUS y protege APIM
(segun Kora); aqui igual, sin autenticacion propia: NO exponer fuera de un ambiente de pruebas."""
import json

import azure.functions as func

from mpp_opex.handlers import get_audit, get_params, load_params
from mpp_opex.registry import build_repository
from mpp_admin import handlers as admin_handlers
from mpp_admin.registry import build_repositories

app = func.FunctionApp(http_auth_level=func.AuthLevel.ANONYMOUS)
_repo = build_repository()
_admin_repos = build_repositories()  # tablas administrables (TO_100, VIV_023)


def _json(status, body):
    return func.HttpResponse(json.dumps(body, ensure_ascii=False), status_code=status, mimetype="application/json")


@app.route(route="get-params", methods=["GET"])
def get_params_fn(req: func.HttpRequest) -> func.HttpResponse:
    return _json(*get_params(_repo, dict(req.params)))


@app.route(route="load-params", methods=["POST"])
def load_params_fn(req: func.HttpRequest) -> func.HttpResponse:
    headers = {k.lower(): v for k, v in req.headers.items()}
    return _json(*load_params(_repo, dict(req.params), headers, req.get_body()))


@app.route(route="get-audit", methods=["GET"])
def get_audit_fn(req: func.HttpRequest) -> func.HttpResponse:
    return _json(*get_audit(_repo, dict(req.params)))


@app.route(route="admin/{op}", methods=["GET", "POST", "PUT", "DELETE"])
def admin_fn(req: func.HttpRequest) -> func.HttpResponse:
    """get-table, get-catalog, get-audit, save-record (POST/PUT) y delete-record. ESCRITO, NO EJECUTADO."""
    headers = {k.lower(): v for k, v in req.headers.items()}
    return _json(*admin_handlers.handle(_admin_repos, req.method, req.route_params["op"], dict(req.params), headers, req.get_body()))
