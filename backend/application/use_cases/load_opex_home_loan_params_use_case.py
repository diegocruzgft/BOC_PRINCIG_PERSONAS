"""Caso de uso de cargue masivo OPEX Vivienda (patron de load_opex_params_use_case.py; el codigo real no esta
disponible, este es codigo propio del sandbox). Valida SOLO lo que el SP no puede cubrir: lectura y estructura del Excel
(archivo ilegible, encabezados faltantes o duplicados, sin registros). Todo lo demas (obligatorios y tipos, rangos,
catalogos, plazos, duplicados, S0 v2) lo valida SP_MERGE_VIV_TASAS_OPEX (pasos 1 a 11); aqui se arma @items_json y se
interpreta ok/message del SP. Reemplazo total (@truncate = 1) solo si TODO valida. Sin SQL, sin Azure Functions."""
import logging
import unicodedata
from dataclasses import dataclass, field
import json
import re
from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional

import config
from domain.exceptions import RepositoryError
from infrastructure.repositories.opex_home_loan_repository import OpexHomeLoanRepository
from utils.xlsx_reader import XlsxError, read_rows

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


def is_blank(v):
    return v is None or (isinstance(v, str) and v.strip() == "")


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


def cell_text(v):
    """Celda del Excel -> texto para @items_json (el SP convierte con TRY_CONVERT). Los enteros guardados como float
    (12.0) se envian como entero; el resto se envia tal cual (el SP rechaza lo que no sea del tipo)."""
    if v is None or (isinstance(v, str) and v.strip() == ""):
        return None
    if isinstance(v, bool):
        return str(v)
    if isinstance(v, float):
        return str(int(v)) if v.is_integer() else format(Decimal(repr(v)), "f")
    return norm(v)


def read_items(data, user, processed_at):
    """bytes xlsx -> (items para @items_json, errores de estructura). Si hay errores NO se llama al SP."""
    try:
        rows = read_rows(data)
    except XlsxError as exc:
        return [], [err("ESTRUCTURA_INVALIDA", str(exc))]
    start = next((i for i, r in enumerate(rows) if any(not is_blank(c) for c in r)), None)
    if start is None:
        return [], [err("ESTRUCTURA_INVALIDA", "El archivo esta vacio")]
    header_row = start + 1  # numero de fila Excel del encabezado
    header = [None if is_blank(c) else norm(c) for c in rows[start]]
    seen, dups = {}, []
    for i, name in enumerate(header):
        if name is None:
            continue
        if name in seen and name not in dups:
            dups.append(name)
        seen.setdefault(name, i)
    errors = [err("COLUMNA_DUPLICADA", "La columna '%s' esta duplicada en el archivo" % n, fila=header_row, columna=n)
              for n in dups]
    valid = config.CONFIG_JSON_OPEX_VIVIENDA["VALID_COLUMNS"]
    errors += [err("COLUMNA_FALTANTE", "Falta la columna obligatoria '%s'" % c, fila=header_row, columna=c)
               for c in valid if norm(c) not in seen]
    if errors:
        return [], errors
    idx = {config.COLUMN_TO_FIELD[c]: seen[norm(c)] for c in valid}  # columnas adicionales: se ignoran
    items = []
    for row in rows[start + 1:]:
        cells = {f: (row[i] if i < len(row) else None) for f, i in idx.items()}
        if all(is_blank(c) for c in cells.values()):
            continue
        items.append({"Producto": config.producto_vivienda(), "Segmento": cell_text(cells["segmento"]),
                      "Linea": cell_text(cells["linea"]), "RangoPlazoInferior": cell_text(cells["rango_plazo_inferior"]),
                      "RangoMontoInferior": cell_text(cells["rango_monto_inferior"]), "OpexEa": cell_text(cells["opex_ea"]),
                      "UserName": user, "ProcessedDate": processed_at.strftime("%Y-%m-%dT%H:%M:%S.000")})
    if not items:
        return [], [err("ESTRUCTURA_INVALIDA", "El archivo no tiene registros")]
    return items, []


class LoadOpexHomeLoanParamsUseCase:
    def __init__(self, repository: OpexHomeLoanRepository):
        self.repo = repository

    def execute(self, file_bytes, file_name, user):
        processed_at = datetime.now(timezone.utc).replace(microsecond=0, tzinfo=None)
        items, errors = read_items(file_bytes, user, processed_at)
        if errors:
            return self._reject(user, file_name, errors)
        try:
            sp = self.repo.merge(json.dumps(items, ensure_ascii=False), True, user, file_name, processed_at)
        except RepositoryError as exc:
            log.error("Fallo de repositorio en cargue: %s", exc)
            return LoadResult(False, errors=[err("ERROR_REPOSITORIO", "No se pudo guardar el cargue; no se modifico la informacion")])
        if not sp.ok:  # el repositorio ya audito el rechazo con el message del SP
            code = "LLAVE_DUPLICADA" if (sp.message or "").startswith(DUP_PREFIX) else "VALIDACION_SP"
            return LoadResult(False, errors=[err(code, sp.message)])
        return LoadResult(True, sp.insertados, sp.registros_anteriores, [], iso(sp.fecha_hora))

    def _reject(self, user, file_name, errors):
        try:
            self.repo.log_rejection(user, file_name, "; ".join(e["mensaje"] for e in errors[:5]))
        except Exception:  # la auditoria del rechazo no debe tapar el error de validacion
            log.exception("No se pudo auditar el cargue rechazado")
        return LoadResult(False, errors=errors)
