"""Azure Functions (modelo v2 de Python): punto de entrada. ESCRITO Y NO EJECUTADO: no hay Azure Functions Core Tools.
Registra el blueprint de los parametros (OPEX Vivienda, % depositos actuales, ...). En el real el nivel de autorizacion es ANONYMOUS y protege APIM
(segun Kora); aqui igual, sin autenticacion propia: NO exponer fuera de un ambiente de pruebas."""
import azure.functions as func

from api import opex_home_loan_blueprint
from dependencies import build_repositories

app = func.FunctionApp(http_auth_level=func.AuthLevel.ANONYMOUS)
opex_home_loan_blueprint.init(build_repositories())  # {serviceType: repositorio}
app.register_functions(opex_home_loan_blueprint.bp)
