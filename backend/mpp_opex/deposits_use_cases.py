"""TO_113 % disponibilidad de depositos actuales. (1) Vista del ultimo cargue: fecha, usuario y ultimo valor guardado, sin
criterios de orden. (2) Guardado del valor (SUSTITUTO del sandbox: el funcionamiento real del parametro no se conoce y
no debe cambiar; ver config.deposits_validate_range). Codigo propio de la fabrica."""
import logging
from decimal import Decimal

from . import config
from .domain import format_opex, parse_opex
from .paging import InvalidRequest
from .ports import RepositoryError

log = logging.getLogger(__name__)


def _view(last):
    if last is None:
        return None
    return {"usuario": last["usuario"], "fecha_hora": last["fecha_hora"], "valor": format_opex(last["valor"])}


class GetLastDepositsUseCase:
    def __init__(self, repository):
        self.repo = repository

    def execute(self, query):
        last = _view(self.repo.get_last())
        out = {"ultimo_cargue": last}  # fecha y hora en UTC (supuesto del piloto D15)
        if last is None:
            out["mensaje"] = config.DEPOSITS_NO_LOADS_MESSAGE
        return out


class SaveDepositsUseCase:
    def __init__(self, repository):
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
            saved = self.repo.save(value, user)
        except RepositoryError as exc:
            log.error("Fallo guardando % depositos: %s", exc)
            return 500, {"error": "No se pudo guardar el valor; no hubo cambios"}
        return 200, {"ultimo_cargue": _view(saved)}
