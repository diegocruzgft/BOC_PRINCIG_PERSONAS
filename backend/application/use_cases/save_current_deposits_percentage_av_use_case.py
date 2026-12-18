"""TO_113: guardado manual del valor unico (en el real ya existe saveParam; este es el equivalente del sandbox). El valor se valida
con la regla SUSTITUTA de porcentaje (config.deposits_validate_range): la regla real del banco no se conoce y no debe cambiar.
Reglas de negocio aqui; el repositorio solo inserta. Sin SQL."""
import logging
from decimal import Decimal

import config
from application.use_cases.get_current_deposits_percentage_av_use_case import last_load_view
from application.use_cases.load_opex_home_loan_params_use_case import parse_opex
from domain.entities.currentDepositsPercentageAv import CurrentDepositsPercentageAv
from domain.exceptions import InvalidRequest, RepositoryError
from infrastructure.repositories.generic_single_table_repository import GenericSingleTableRepository

log = logging.getLogger(__name__)


class SaveCurrentDepositsPercentageAvUseCase:
    def __init__(self, repository: GenericSingleTableRepository):
        self.repo = repository

    def execute(self, body, user):
        """body: dict {'valor': ...}. -> (status, dict)."""
        if not isinstance(body, dict) or "valor" not in body:
            raise InvalidRequest("Se espera un JSON {\"valor\": <numero>}")
        if config.deposits_validate_range():
            value, e = parse_opex(body["valor"])
            if e:
                return 422, {"errores": [{"codigo": "VALOR_INVALIDO", "mensaje": "'valor' " + e}]}
        else:
            try:
                value = Decimal(str(body["valor"]))
            except Exception:
                return 422, {"errores": [{"codigo": "VALOR_INVALIDO", "mensaje": "'valor' debe ser numerico"}]}
        try:
            saved = self.repo.save(CurrentDepositsPercentageAv(valor=value, usuario_cargue=user))
        except RepositoryError as exc:
            log.error("Fallo guardando % depositos: %s", exc)
            return 500, {"error": "No se pudo guardar el valor; no hubo cambios"}
        return 200, {"ultimo_cargue": last_load_view(saved)}
