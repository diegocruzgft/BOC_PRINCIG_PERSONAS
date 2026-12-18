"""Caso de uso de cargue masivo RP Actual Vivienda (patron de load_opex_params_use_case.py; el codigo real no esta
disponible, este es codigo propio del sandbox). Alineado al SP real de cargue: el SP (SP_MERGE_VIV_TASAS_RNTB_PND_CT) hace las
validaciones de sus pasos 1 a 11 (JSON, obligatorios y tipos, rangos S020-5 y decimales, catalogos, duplicados S0 v2); aqui NO
se repiten. Aqui viven SOLO:
  * la estructura del archivo Excel (columnas faltantes/duplicadas, archivo vacio): el SP no la ve;
  * las reglas por confirmar que el SP no cubre y que deben poder activarse o desactivarse sin cambiar la base, en config.cwp_flags():
    escala S020-2, ponderacion S020-3 y Piso <= Techo S020-6. Se evaluan por fila con numero de fila; solo sobre las celdas que
    se pueden leer como numero (lo demas lo rechaza el SP con su mensaje).
Supuestos trazados: S0 v2 (mensaje de duplicado, lo arma el SP), S020-1 (solo Excel, reemplazo total), S020-4 (columnas = CONFIG_JSON_CWP + Linea).
Reemplazo total solo si TODO valida; un cargue fallido no cambia nada. Sin SQL, sin Azure Functions."""
import json
import logging
import re
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation

import config
from application.use_cases.load_opex_home_loan_params_use_case import LoadResult, err, is_blank, iso, norm
from domain.exceptions import RepositoryError
from infrastructure.repositories.current_weighted_profitability_home_loan_repository import CurrentWeightedProfitabilityHomeLoanRepository
from utils.xlsx_reader import XlsxError, read_rows

log = logging.getLogger(__name__)

DUP_PREFIX = "El registro que intenta cargar ya existe para la llave "   # S0 v2: el texto completo lo arma el SP
# Propiedades PascalCase de @items_json del SP, por campo interno
JSON_PROPS = {"segmento": "Segmento", "linea": "Linea", "rango_inferior": "RangoInferiorRpActual", "cluster": "Cluster",
              "rango_cluster": "RangoCluster", "piso": "PisoRpActual", "techo": "TechoRpActual",
              "pond_actual": "PondPortafolioActual", "pond_nuevo": "PondPortafolioNuevo"}
ERROR_LIMIT = 100


def fmt(d):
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


def to_decimal(v):
    """Celda -> Decimal en puntos porcentuales, o None si no se puede leer como numero (el SP dara el mensaje). Acepta
    12.5, '12.5', '12,5' y '12.5%' (misma regla de lectura del SP: se quita %, coma -> punto)."""
    if v is None or isinstance(v, bool):
        return None
    try:
        if isinstance(v, (int, float)):
            d = Decimal(repr(v))
        else:
            s = str(v).replace("%", "").replace(",", ".").strip()
            if not re.fullmatch(r"[+-]?(\d+(\.\d*)?|\.\d+)", s):
                return None
            d = Decimal(s)
    except InvalidOperation:
        return None
    return d if d.is_finite() else None


def _group_key(rec, group_by):
    return tuple(rec[g].casefold() if isinstance(rec[g], str) else rec[g] for g in group_by)


def check_escala(entries, group_by, strict):
    """S020-2 (regla por confirmar). entries: [(fila, rec)] con rec completo y sin llave duplicada. Se ORDENA por
    Rango_inferior dentro de cada grupo (el orden de filas del archivo no importa) y, si `strict`, se rechaza el rango
    inferior repetido. Devuelve lista de errores (cada uno con 'fila' = la fila posterior del archivo)."""
    if not strict:
        return []
    groups = {}
    for fila, rec in entries:
        groups.setdefault(_group_key(rec, group_by), []).append((rec["rango_inferior"], fila, rec))
    errors = []
    for items in groups.values():
        items.sort(key=lambda t: (t[0], t[1]))  # orden creciente; a igual valor, por fila
        for (prev_v, prev_f, _), (v, fila, rec) in zip(items, items[1:]):
            if v == prev_v:
                e = err("ESCALA_RANGO_REPETIDO",
                        "Rango_inferior_RP_actual %s se repite dentro del Clúster '%s' y Rango_cluster '%s' "
                        "(filas %d y %d): la escala debe ser de menor a mayor sin repetidos"
                        % (fmt(v), rec["cluster"], rec["rango_cluster"], prev_f, fila),
                        columna="Rango_inferior_RP_actual")
                e["fila"] = fila
                errors.append(e)
    return errors


def read_items(data, user, processed_at):
    """bytes xlsx -> (items para @items_json, filas para las reglas por confirmar [(fila, celdas)], errores de estructura).
    Si hay errores NO se llama al SP."""
    col_field = config.cwp_column_to_field()
    valid = config.cwp_valid_columns()
    try:
        rows = read_rows(data)
    except XlsxError as exc:
        return [], [], [err("ESTRUCTURA_INVALIDA", str(exc))]
    start = next((i for i, r in enumerate(rows) if any(not is_blank(c) for c in r)), None)
    if start is None:
        return [], [], [err("ESTRUCTURA_INVALIDA", "El archivo esta vacio")]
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
    errors += [err("COLUMNA_FALTANTE", "Falta la columna obligatoria '%s'" % c, fila=header_row, columna=c)
               for c in valid if norm(c) not in seen]
    if errors:
        return [], [], errors
    idx = {col_field[c]: seen[norm(c)] for c in valid}  # columnas adicionales: se ignoran
    items, cells_by_row = [], []
    for n, row in enumerate(rows[start + 1:], start=header_row + 1):
        cells = {f: (row[i] if i < len(row) else None) for f, i in idx.items()}
        if all(is_blank(c) for c in cells.values()):
            continue
        item = {JSON_PROPS[f]: cell_text(cells[f]) for f in config.CWP_FIELDS}
        item.update({"UserName": user, "ProcessedDate": processed_at.strftime("%Y-%m-%dT%H:%M:%S.000")})
        items.append(item)
        cells_by_row.append((n, cells))
    if not items:
        return [], [], [err("ESTRUCTURA_INVALIDA", "El archivo no tiene registros")]
    return items, cells_by_row, []


def check_business_rules(cells_by_row):
    """Reglas por confirmar (S020-2, S020-3, S020-6), conmutables en config.cwp_flags(). -> lista de errores con fila."""
    fl = config.cwp_flags()
    col_of = {f: c for c, f in config.cwp_column_to_field().items()}
    errors, keys, scale_entries = [], set(), []
    for n, cells in cells_by_row:
        num = {f: to_decimal(cells[f]) for f in config.CWP_PCT_FIELDS}
        txt = {f: (None if is_blank(cells[f]) else norm(cells[f])) for f in config.CWP_TEXT_FIELDS}
        row_errors = []
        # S020-3: ponderacion actual + nueva = 100 con tolerancia
        if fl["validar_ponderacion"] and num["pond_actual"] is not None and num["pond_nuevo"] is not None:
            total = num["pond_actual"] + num["pond_nuevo"]
            if abs(total - 100) > fl["ponderacion_tolerancia"]:
                row_errors.append(err("PONDERACION_NO_SUMA_100",
                                      "La suma de '%s' y '%s' es %s y debe ser 100 (tolerancia %s)"
                                      % (col_of["pond_actual"], col_of["pond_nuevo"], fmt(total), fmt(fl["ponderacion_tolerancia"])),
                                      columna=col_of["pond_actual"]))
        # S020-6 (por confirmar, apagada por defecto)
        if fl["validar_piso_le_techo"] and num["piso"] is not None and num["techo"] is not None and num["piso"] > num["techo"]:
            row_errors.append(err("PISO_MAYOR_TECHO", "'%s' (%s) no puede ser mayor que '%s' (%s)"
                                  % (col_of["piso"], fmt(num["piso"]), col_of["techo"], fmt(num["techo"])), columna=col_of["piso"]))
        # S020-2: solo filas completas; una fila con la llave repetida la reporta el SP (S0 v2), no la escala
        rec = dict(txt, rango_inferior=num["rango_inferior"])
        if all(rec[f] is not None for f in ("segmento", "linea", "rango_inferior", "cluster", "rango_cluster")):
            k = tuple(rec[x].casefold() if x in config.CWP_TEXT_FIELDS else rec[x] for x in config.CWP_KEY_FIELDS)
            if k not in keys:
                keys.add(k)
                if all(rec[g] is not None for g in fl["escala_agrupar_por"]):
                    scale_entries.append((n, rec))
        for e in row_errors:
            e["fila"] = n
        errors += row_errors
    errors += check_escala(scale_entries, fl["escala_agrupar_por"], fl["escala_estricta"])  # S020-2
    errors.sort(key=lambda e: e["fila"] or 0)
    if len(errors) > ERROR_LIMIT:
        errors = errors[:ERROR_LIMIT] + [err("DEMASIADOS_ERRORES", "Se muestran los primeros %d errores" % ERROR_LIMIT)]
    return errors


class LoadCurrentWeightedProfitabilityHomeLoanParamsUseCase:
    def __init__(self, repository: CurrentWeightedProfitabilityHomeLoanRepository):
        self.repo = repository

    def execute(self, file_bytes, file_name, user):
        processed_at = datetime.now(timezone.utc).replace(microsecond=0, tzinfo=None)
        items, cells_by_row, errors = read_items(file_bytes, user, processed_at)
        if not errors:
            errors = check_business_rules(cells_by_row)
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
