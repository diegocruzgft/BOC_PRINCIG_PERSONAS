"""Blueprint de Azure Functions (modelo v2) de las tablas administrables. ESCRITO Y NO EJECUTADO: no hay Azure Functions
Core Tools en el entorno. Envoltorio delgado sobre admin_params_controller; se registra en function_app.py."""
import json

import azure.functions as func

from api.admin_params_controller import handle

bp = func.Blueprint()
_repos = {}


def init(repositories):
    """Recibe los repositorios (uno por tabla) desde function_app.py (raiz de composicion)."""
    global _repos
    _repos = repositories


@bp.route(route="admin/{op}", methods=["GET", "POST", "PUT", "DELETE"])
def admin_fn(req: func.HttpRequest) -> func.HttpResponse:
    """get-table, get-catalog, get-audit, save-record (POST/PUT) y delete-record."""
    headers = {k.lower(): v for k, v in req.headers.items()}
    status, body = handle(_repos, req.method, req.route_params["op"], dict(req.params), headers, req.get_body())
    return func.HttpResponse(json.dumps(body, ensure_ascii=False), status_code=status, mimetype="application/json")
