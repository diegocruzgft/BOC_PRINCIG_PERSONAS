"""Blueprint de Azure Functions (modelo v2) de los parametros de Vivienda. ESCRITO Y NO EJECUTADO: no hay Azure Functions
Core Tools en el entorno. Envoltorio delgado sobre home_loan_params_controller; se registra en function_app.py."""
import json

import azure.functions as func

from api.home_loan_params_controller import get_audit, get_params, load_params, update_param

bp = func.Blueprint()
_repos = None


def init(repositories):
    """Recibe los repositorios (dict paramType -> repositorio) desde function_app.py (raiz de composicion)."""
    global _repos
    _repos = repositories


def _json(status, body):
    return func.HttpResponse(json.dumps(body, ensure_ascii=False), status_code=status, mimetype="application/json")


@bp.route(route="get-params", methods=["GET"])
def get_params_fn(req: func.HttpRequest) -> func.HttpResponse:
    return _json(*get_params(_repos, dict(req.params)))


@bp.route(route="load-params", methods=["POST"])
def load_params_fn(req: func.HttpRequest) -> func.HttpResponse:
    headers = {k.lower(): v for k, v in req.headers.items()}
    return _json(*load_params(_repos, dict(req.params), headers, req.get_body()))


@bp.route(route="get-audit", methods=["GET"])
def get_audit_fn(req: func.HttpRequest) -> func.HttpResponse:
    return _json(*get_audit(_repos, dict(req.params)))


@bp.route(route="update-param", methods=["PUT"])
def update_param_fn(req: func.HttpRequest) -> func.HttpResponse:
    headers = {k.lower(): v for k, v in req.headers.items()}
    return _json(*update_param(_repos, dict(req.params), headers, req.get_body()))
