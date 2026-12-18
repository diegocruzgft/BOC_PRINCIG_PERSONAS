"""Blueprint de Azure Functions (modelo v2) del parametro OPEX Vivienda. ESCRITO Y NO EJECUTADO: no hay Azure Functions
Core Tools en el entorno. Envoltorio delgado sobre opex_home_loan_controller; se registra en function_app.py."""
import json

import azure.functions as func

from api.opex_home_loan_controller import get_audit, get_params, load_params, save_param

bp = func.Blueprint()
_repo = None


def init(repository):
    """Recibe los repositorios ({serviceType: repositorio}) desde function_app.py (raiz de composicion)."""
    global _repo
    _repo = repository


def _json(status, body):
    return func.HttpResponse(json.dumps(body, ensure_ascii=False), status_code=status, mimetype="application/json")


@bp.route(route="get-params", methods=["GET"])
def get_params_fn(req: func.HttpRequest) -> func.HttpResponse:
    return _json(*get_params(_repo, dict(req.params)))


@bp.route(route="load-params", methods=["POST"])
def load_params_fn(req: func.HttpRequest) -> func.HttpResponse:
    headers = {k.lower(): v for k, v in req.headers.items()}
    return _json(*load_params(_repo, dict(req.params), headers, req.get_body()))


@bp.route(route="get-audit", methods=["GET"])
def get_audit_fn(req: func.HttpRequest) -> func.HttpResponse:
    return _json(*get_audit(_repo, dict(req.params)))


@bp.route(route="save-param", methods=["POST"])
def save_param_fn(req: func.HttpRequest) -> func.HttpResponse:  # TO_113 (valor unico; en el real ya existe saveParam)
    headers = {k.lower(): v for k, v in req.headers.items()}
    return _json(*save_param(_repo, dict(req.params), headers, req.get_body()))
