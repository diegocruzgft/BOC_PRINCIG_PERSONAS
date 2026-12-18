"""Azure Functions (modelo v2 de Python): punto de entrada. ESCRITO Y NO EJECUTADO: no hay Azure Functions Core Tools.
Registra los blueprints del parametro OPEX Vivienda y de las tablas administrables. En el real el nivel de autorizacion es ANONYMOUS y protege APIM
(segun Kora); aqui igual, sin autenticacion propia: NO exponer fuera de un ambiente de pruebas."""
import azure.functions as func

from api import admin_params_blueprint, opex_home_loan_blueprint
from dependencies import build_admin_repositories, build_repository

app = func.FunctionApp(http_auth_level=func.AuthLevel.ANONYMOUS)
opex_home_loan_blueprint.init(build_repository())
app.register_functions(opex_home_loan_blueprint.bp)
admin_params_blueprint.init(build_admin_repositories())  # tablas administrables (TO_100, VIV_023)
app.register_functions(admin_params_blueprint.bp)
