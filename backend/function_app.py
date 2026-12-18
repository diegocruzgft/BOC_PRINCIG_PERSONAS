"""Azure Functions (modelo v2 de Python): punto de entrada. ESCRITO Y NO EJECUTADO: no hay Azure Functions Core Tools.
Registra el blueprint del parametro OPEX Vivienda. En el real el nivel de autorizacion es ANONYMOUS y protege APIM
(segun Kora); aqui igual, sin autenticacion propia: NO exponer fuera de un ambiente de pruebas."""
import json

import azure.functions as func

from api import opex_home_loan_blueprint
from dependencies import build_repository
from mpp_admin import handlers as admin_handlers
from mpp_admin.registry import build_repositories

app = func.FunctionApp(http_auth_level=func.AuthLevel.ANONYMOUS)
opex_home_loan_blueprint.init(build_repository())
app.register_functions(opex_home_loan_blueprint.bp)
_admin_repos = build_repositories()  # tablas administrables (TO_100, VIV_023)


@app.route(route="admin/{op}", methods=["GET", "POST", "PUT", "DELETE"])
def admin_fn(req: func.HttpRequest) -> func.HttpResponse:
    """get-table, get-catalog, get-audit, save-record (POST/PUT) y delete-record. ESCRITO, NO EJECUTADO."""
    headers = {k.lower(): v for k, v in req.headers.items()}
    status, body = admin_handlers.handle(_admin_repos, req.method, req.route_params["op"], dict(req.params), headers, req.get_body())
    return func.HttpResponse(json.dumps(body, ensure_ascii=False), status_code=status, mimetype="application/json")
