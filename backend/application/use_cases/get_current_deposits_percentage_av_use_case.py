"""TO_113 % disponibilidad de depositos actuales: vista del ultimo cargue (fecha, usuario y ultimo valor guardado), sin criterios de
orden ni paginacion (valor unico). Solo lectura. Sin SQL: el repositorio entrega la entidad."""
import config
from application.use_cases.load_opex_home_loan_params_use_case import format_opex, iso
from infrastructure.repositories.generic_single_table_repository import GenericSingleTableRepository


def last_load_view(last):
    """Entidad CurrentDepositsPercentageAv -> dict del contrato de la API (fecha y hora en UTC; supuesto del piloto D15)."""
    if last is None:
        return None
    return {"usuario": last.usuario_cargue, "fecha_hora": iso(last.fecha_cargue), "valor": format_opex(last.valor)}


class GetCurrentDepositsPercentageAvUseCase:
    def __init__(self, repository: GenericSingleTableRepository):
        self.repo = repository

    def execute(self, query):
        last = last_load_view(self.repo.get_last())
        out = {"ultimo_cargue": last}
        if last is None:
            out["mensaje"] = config.DEPOSITS_NO_LOADS_MESSAGE
        return out
