"""Caso de uso de cargue masivo OPEX Vivienda (patron de load_opex_params_use_case.py; el codigo real no esta
disponible, este es codigo propio del sandbox). Aqui viven TODAS las reglas de negocio del cargue (estructura del
archivo, tipos, rangos, catalogos, llave duplicada); el repositorio solo accede a datos.
Reemplazo total solo si TODO valida; un cargue fallido no cambia nada. Sin SQL, sin Azure Functions."""
import logging
import re
import unicodedata
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal, InvalidOperation
from typing import List, Optional

import config
from domain.entities.parameters_home_loan.opex_home_loan import OpexHomeLoan
from domain.exceptions import RepositoryError
from infrastructure.repositories.opex_home_loan_repository import OpexHomeLoanRepository
from utils.xlsx_reader import XlsxError, read_rows

log = logging.getLogger(__name__)

INT32_MAX = 2**31 - 1
INT64_MAX = 2**63 - 1
DUP_MESSAGE = "El registro que intenta cargar ya existe para la llave {key}"  # S0: pendiente de validacion del negocio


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


def parse_opex(v):
    """-> (Decimal, error). Porcentaje 0..100. Acepta 12.5, '12.5', '12.5%' (punto decimal; SIN convertir fracciones:
    0.125 significa 0.125 %). NO_DEFINIDO D13: coma decimal rechazada; maximo de decimales = OPEX_EA_MAX_DECIMALS."""
    if isinstance(v, bool):
        return None, "debe ser un numero decimal o porcentaje"
    try:
        if isinstance(v, str):
            s = v.strip()
            if s.endswith("%"):
                s = s[:-1].strip()
            if not re.fullmatch(r"[+-]?(\d+(\.\d*)?|\.\d+)", s):
                return None, "debe ser un numero decimal o porcentaje (punto decimal, ej. 12.5 o 12.5%)"
            d = Decimal(s)
        elif isinstance(v, (int, float)):
            d = Decimal(repr(v))
        else:
            return None, "debe ser un numero decimal o porcentaje"
    except InvalidOperation:
        return None, "debe ser un numero decimal o porcentaje"
    if not d.is_finite() or d < 0 or d > 100:
        return None, "debe estar entre 0 y 100"
    if -d.normalize().as_tuple().exponent > config.opex_max_decimals():
        return None, "admite maximo %d decimales" % config.opex_max_decimals()
    return d, None


def format_opex(d):
    return format(Decimal(d).normalize(), "f")


def key_text(rec):
    return " - ".join(str(rec[k]) for k in config.KEY_FIELDS)


def validate_file(data, catalogs):
    """bytes xlsx + catalogos -> (registros: lista de OpexHomeLoan, errores).
    Si errores no esta vacia NO se debe cargar nada."""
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
    if len(rows) == start + 1:
        return [], [err("ESTRUCTURA_INVALIDA", "El archivo no tiene registros")]
    idx = {config.COLUMN_TO_FIELD[c]: seen[norm(c)] for c in valid}  # columnas adicionales: se ignoran
    cat_seg = {norm(s).casefold(): s for s in catalogs.segmentos}
    cat_lin = {norm(s).casefold(): s for s in catalogs.lineas}
    records, keys = [], {}
    limit = config.max_errors()
    for n, row in enumerate(rows[start + 1:], start=header_row + 1):  # n = fila Excel
        cells = {f: (row[i] if i < len(row) else None) for f, i in idx.items()}
        if all(is_blank(c) for c in cells.values()):
            continue
        rec, row_errors = {}, []
        for f, col in zip(config.COLUMN_TO_FIELD.values(), valid):
            if is_blank(cells[f]):
                row_errors.append(err("VALOR_AUSENTE", "El campo '%s' es obligatorio" % col, columna=col))
        for f, col, catalog, label in (("segmento", valid[0], cat_seg, "SEGMENTOS"),
                                       ("linea", valid[1], cat_lin, "LINEAS_CREDITO")):
            if not is_blank(cells[f]):
                text = norm(cells[f])
                rec[f] = catalog.get(text.casefold())
                if rec[f] is None:
                    rec[f] = text
                    row_errors.append(err("FUERA_DE_CATALOGO", "El valor '%s' de '%s' no existe en %s" % (text, col, label), columna=col))
        for f, col, upper in (("rango_plazo_inferior", valid[2], INT32_MAX), ("rango_monto_inferior", valid[3], INT64_MAX)):
            if not is_blank(cells[f]):
                val, e = parse_int(cells[f], upper)
                if e:
                    row_errors.append(err("VALOR_INVALIDO", "'%s' %s" % (col, e), columna=col))
                else:
                    rec[f] = val
        if not is_blank(cells["opex_ea"]):
            val, e = parse_opex(cells["opex_ea"])
            if e:
                row_errors.append(err("VALOR_INVALIDO", "'%s' %s" % (valid[4], e), columna=valid[4]))
            else:
                rec["opex_ea"] = val
        if "rango_plazo_inferior" in rec and rec["rango_plazo_inferior"] not in catalogs.plazos:
            row_errors.append(err("FUERA_DE_CATALOGO", "El plazo %s de '%s' no existe en PRODUCTO_PLAZOS" % (rec["rango_plazo_inferior"], valid[2]), columna=valid[2]))
        if all(k in rec for k in config.KEY_FIELDS):
            k = tuple(rec[x] if x not in ("segmento", "linea") else rec[x].casefold() for x in config.KEY_FIELDS)
            if k in keys:
                row_errors.append(err("LLAVE_DUPLICADA", DUP_MESSAGE.format(key=key_text(rec))))
            else:
                keys[k] = n
        for e in row_errors:
            e["fila"] = n
        errors += row_errors
        records.append(rec)
        if len(errors) >= limit:
            errors = errors[:limit]
            errors.append(err("DEMASIADOS_ERRORES", "Se muestran los primeros %d errores" % limit))
            break
    if not errors and not records:
        return [], [err("ESTRUCTURA_INVALIDA", "El archivo no tiene registros")]
    if errors:
        return [], errors
    return [OpexHomeLoan(**r) for r in records], []


class LoadOpexHomeLoanParamsUseCase:
    def __init__(self, repository: OpexHomeLoanRepository):
        self.repo = repository

    def execute(self, file_bytes, file_name, user):
        catalogs = self.repo.get_catalogs(config.producto_vivienda())
        records, errors = validate_file(file_bytes, catalogs)
        if errors:
            return self._reject(user, file_name, errors)
        try:
            audit = self.repo.replace_all(records, user, file_name)
        except RepositoryError as exc:
            log.error("Fallo de repositorio en cargue: %s", exc)
            return self._reject(user, file_name, [err("ERROR_REPOSITORIO", "No se pudo guardar el cargue; no se modifico la informacion")])
        return LoadResult(True, audit.registros_nuevos, audit.registros_anteriores, [], iso(audit.fecha_hora))

    def _reject(self, user, file_name, errors):
        try:
            self.repo.log_rejection(user, file_name, "; ".join(e["mensaje"] for e in errors[:5]))
        except Exception:  # la auditoria del rechazo no debe tapar el error de validacion
            log.exception("No se pudo auditar el cargue rechazado")
        return LoadResult(False, errors=errors)
