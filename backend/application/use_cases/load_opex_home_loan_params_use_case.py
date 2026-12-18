"""Fachada de la API para el cargue masivo OPEX Vivienda. La logica de cargue es la de la plantilla (LoadVivOpexUseCase,
en load_viv_opex_use_case.py: columnas de TBL_CONF_GRID, entidad VivOpex por fila, bulk_upsert al SP). Esta clase solo adapta
ese caso de uso al contrato de la API del sandbox (LoadResult con codigo/mensaje/fila) y escribe la auditoria app-side
(exitoso o rechazado). Todo lo que el SP valida (obligatorios y tipos, catalogos, plazos, duplicados, S0 v2) sigue en
SP_MERGE_VIV_TASAS_OPEX. Reemplazo total (truncate = 1) solo si TODO valida. Sin SQL, sin Azure Functions."""
import logging
import re
import unicodedata
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from typing import Optional

from application.use_cases.load_viv_opex_use_case import LoadVivOpexUseCase
from infrastructure.repositories.opex_home_loan_repository import OpexHomeLoanRepository
from utils.errors import AppError
from utils.time import get_current_date

log = logging.getLogger(__name__)

INT32_MAX = 2**31 - 1
INT64_MAX = 2**63 - 1
DUP_PREFIX = "El registro que intenta cargar ya existe para la llave "   # S0 v2: el texto completo lo arma el SP


@dataclass
class LoadResult:
    ok: bool
    loaded: int = 0
    replaced: int = 0
    errors: list = field(default_factory=list)
    fecha_hora: Optional[str] = None

    def to_dict(self):
        return {"ok": self.ok, "registros_cargados": self.loaded, "registros_reemplazados": self.replaced,
                "errores": self.errors, "fecha_hora": self.fecha_hora}


def iso(dt: Optional[datetime]) -> Optional[str]:
    """Formato de fecha del contrato de la API (UTC, AAAA-MM-DDThh:mm:ssZ)."""
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ") if dt else None


def err(code, message, fila=None, columna=None):
    return {"codigo": code, "mensaje": message, "fila": fila, "columna": columna}


def norm(value):
    return unicodedata.normalize("NFC", str(value)).strip()


def parse_int(v, upper):
    """-> (valor, error). Entero >= 0 (plazo y monto de la HU). Acepta 12, '12', 12.0; rechaza 12.5, 'abc'."""
    if isinstance(v, bool):
        return None, "debe ser un entero"
    if isinstance(v, str):
        s = v.strip()
        if not re.fullmatch(r"[+-]?\d+", s):
            return None, "debe ser un entero"
        n = int(s)
    elif isinstance(v, (int, float)):
        if isinstance(v, float) and not v.is_integer():
            return None, "debe ser un entero"
        n = int(v)
    else:
        return None, "debe ser un entero"
    if n < 0:
        return None, "debe ser mayor o igual a 0"
    if n > upper:
        return None, "supera el maximo almacenable"
    return n, None


def format_opex(d):
    return format(Decimal(d).normalize(), "f")




class LoadOpexHomeLoanParamsUseCase:
    # AppError.code del caso de uso -> codigo del contrato de la API
    CODE_MAP = {"PARSE_ERROR": "ESTRUCTURA_INVALIDA", "BAD_REQUEST": "ESTRUCTURA_INVALIDA", "DB_WRITE_ERROR": "ERROR_REPOSITORIO"}

    def __init__(self, repository: OpexHomeLoanRepository):
        self.repo = repository

    def execute(self, file_bytes, file_name, user):
        processed_at = get_current_date()
        try:
            previous = self.repo.count_all()
            inserted = LoadVivOpexUseCase(self.repo).execute(file_bytes, user, file_name or "archivo.xlsx")
        except AppError as exc:
            return self._reject(exc, user, file_name, processed_at)
        except Exception as exc:  # fallo de lectura de la tabla previa
            log.error("Fallo de repositorio en cargue: %s", exc)
            return LoadResult(False, errors=[err("ERROR_REPOSITORIO", "No se pudo guardar el cargue; no se modifico la informacion")])
        self._audit(user, file_name, processed_at, True, inserted, previous, None)
        return LoadResult(True, inserted, previous, [], iso(processed_at))

    def _reject(self, exc, user, file_name, processed_at):
        details = exc.details or {}
        if exc.code == "DB_WRITE_ERROR":  # la base no se modifico y no hubo respuesta del SP: no se audita
            log.error("Fallo de repositorio en cargue: %s", details.get("reason"))
            return LoadResult(False, errors=[err("ERROR_REPOSITORIO", "No se pudo guardar el cargue; no se modifico la informacion")])
        if details.get("source") == "stored_procedure":
            code = "LLAVE_DUPLICADA" if (exc.message or "").startswith(DUP_PREFIX) else "VALIDACION_SP"
        else:
            code = self.CODE_MAP.get(exc.code, exc.code)
        self._audit(user, file_name, processed_at, False, None, None, exc.message)
        return LoadResult(False, errors=[err(code, exc.message, fila=details.get("fila_excel"), columna=details.get("field") or details.get("column"))])

    def _audit(self, user, file_name, processed_at, ok, inserted, previous, detail):
        try:  # la auditoria no debe tapar el resultado del cargue (el SP ya hizo su commit o rollback)
            self.repo.log_audit(user, file_name, processed_at, ok, inserted, previous, detail)
        except Exception:
            log.exception("No se pudo escribir la auditoria del cargue")
