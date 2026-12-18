"""Raiz de composicion: unico lugar que elige la implementacion de cada repositorio (no es una capa).
SANDBOX_REPOSITORY=memory (por defecto, doble de pruebas) | sql (<Entidad>HomeLoanRepository sobre SQL Server).
Devuelve un dict paramType -> repositorio, una entrada por parametro de Vivienda registrado."""
import config
from infrastructure.repositories.adjustment_compliance_target_profitability_home_loan_repository import AdjustmentComplianceTargetProfitabilityHomeLoanRepository
from infrastructure.repositories.ftp_rate_home_loan_repository import FtpRateHomeLoanRepository
from infrastructure.repositories.in_memory_adjustment_compliance_target_profitability_home_loan_repository import InMemoryAdjustmentComplianceTargetProfitabilityHomeLoanRepository
from infrastructure.repositories.in_memory_ftp_rate_home_loan_repository import InMemoryFtpRateHomeLoanRepository
from infrastructure.repositories.in_memory_viv_opex_repository import InMemoryVivOpexRepository
from infrastructure.repositories.in_memory_other_income_expenses_home_loan_repository import InMemoryOtherIncomeExpensesHomeLoanRepository
from infrastructure.repositories.in_memory_risk_cost_home_loan_repository import InMemoryRiskCostHomeLoanRepository
from infrastructure.repositories.in_memory_risk_cost_pi_home_loan_repository import InMemoryRiskCostPiHomeLoanRepository
from infrastructure.repositories.in_memory_target_profitability_home_loan_repository import InMemoryTargetProfitabilityHomeLoanRepository
from infrastructure.repositories.other_income_expenses_home_loan_repository import OtherIncomeExpensesHomeLoanRepository
from infrastructure.repositories.risk_cost_home_loan_repository import RiskCostHomeLoanRepository
from infrastructure.repositories.risk_cost_pi_home_loan_repository import RiskCostPiHomeLoanRepository
from infrastructure.repositories.target_profitability_home_loan_repository import TargetProfitabilityHomeLoanRepository
from infrastructure.repositories.viv_opex_grid_repository import VivOpexGridRepository

# (repositorio SQL, doble en memoria) de cada parametro; un parametro nuevo se registra anadiendo una linea.
REPOSITORIES = (
    (FtpRateHomeLoanRepository, InMemoryFtpRateHomeLoanRepository),   # VIV_014
    (AdjustmentComplianceTargetProfitabilityHomeLoanRepository, InMemoryAdjustmentComplianceTargetProfitabilityHomeLoanRepository),   # VIV_022
    (RiskCostPiHomeLoanRepository, InMemoryRiskCostPiHomeLoanRepository),   # VIV_016
    (RiskCostHomeLoanRepository, InMemoryRiskCostHomeLoanRepository),   # VIV_015
    (OtherIncomeExpensesHomeLoanRepository, InMemoryOtherIncomeExpensesHomeLoanRepository),   # VIV_019
    (TargetProfitabilityHomeLoanRepository, InMemoryTargetProfitabilityHomeLoanRepository),   # VIV_021
)


def build_repositories():
    use_sql = config.env("SANDBOX_REPOSITORY", "memory") == "sql"
    repos = {config.PARAM_TYPE: (VivOpexGridRepository if use_sql else InMemoryVivOpexRepository)()}   # VIV_018 (plantilla de cargue)
    repos.update({sql_repo.PARAM_TYPE: (sql_repo if use_sql else memory_repo)() for sql_repo, memory_repo in REPOSITORIES})
    return repos
