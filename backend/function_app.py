"""Azure Functions (modelo v2 de Python): punto de entrada. ESCRITO Y NO EJECUTADO: no hay Azure Functions Core Tools.
Registra el blueprint de los parametros de Vivienda. En el real el nivel de autorizacion es ANONYMOUS y protege APIM
(segun Kora); aqui igual, sin autenticacion propia: NO exponer fuera de un ambiente de pruebas."""
import azure.functions as func

from api import home_loan_params_blueprint
from dependencies import build_repositories

app = func.FunctionApp(http_auth_level=func.AuthLevel.ANONYMOUS)
home_loan_params_blueprint.init(build_repositories())
app.register_functions(home_loan_params_blueprint.bp)
