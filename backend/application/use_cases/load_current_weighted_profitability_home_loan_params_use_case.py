"""Caso de uso de cargue masivo RP Actual Vivienda (patron de load_opex_params_use_case.py; el codigo real no esta
disponible, este es codigo propio del sandbox). Aqui viven TODAS las reglas de negocio del cargue: estructura del archivo,
tipos, rangos, catalogos, llave duplicada, escala S020-2, ponderacion S020-3 y las validaciones "por confirmar" S020-5/S020-6,
que se activan o desactivan en config.cwp_flags(). El repositorio y el SP solo acceden a datos.
Supuestos trazados: S0 (mensaje de duplicado), S020-1 (solo Excel, reemplazo total), S020-4 (columnas = CONFIG_JSON_CWP + Linea).
Reemplazo total solo si TODO valida; un cargue fallido no cambia nada. Sin SQL, sin Azure Functions."""
import logging
import re
from decimal import Decimal, InvalidOperation

import config
from application.use_cases.load_opex_home_loan_params_use_case import DUP_MESSAGE, LoadResult, err, is_blank, iso, norm
from domain.entities.parameters_home_loan.current_weighted_profitability_home_loan import CurrentWeightedProfitabilityHomeLoan
from domain.entities.parameters_home_loan.home_loan_catalogs import CurrentWeightedProfitabilityCatalogs
from domain.exceptions import RepositoryError
from infrastructure.repositories.current_weighted_profitability_home_loan_repository import CurrentWeightedProfitabilityHomeLoanRepository
from utils.xlsx_reader import XlsxError, read_rows

log = logging.getLogger(__name__)


def parse_pct(v, lo, hi, decimals):
    """-> (Decimal, error). Porcentaje en puntos porcentuales (12.5 = 12,5 %; sin convertir fracciones). Acepta 12.5,
    '12.5', '12.5%'. Coma decimal rechazada. Rango lo..hi inclusive y maximo `decimals` decimales."""
    msg = "debe ser un numero decimal o porcentaje (punto decimal, ej. 12.5 o 12.5%)"
    if isinstance(v, bool):
        return None, msg
    try:
        if isinstance(v, str):
            s = v.strip()
            if s.endswith("%"):
                s = s[:-1].strip()
            if not re.fullmatch(r"[+-]?(\d+(\.\d*)?|\.\d+)", s):
                return None, msg
            d = Decimal(s)
        elif isinstance(v, (int, float)):
            d = Decimal(repr(v))
        else:
            return None, msg
    except InvalidOperation:
        return None, msg
    if not d.is_finite() or d < lo or d > hi:
        return None, "debe estar entre %s y %s" % (fmt(lo), fmt(hi))
    if -d.normalize().as_tuple().exponent > decimals:
        return None, "admite maximo %d decimales" % decimals
    return d, None


def fmt(d):
    return format(Decimal(d).normalize(), "f")


def key_text(rec):
    return " - ".join(fmt(rec[k]) if k == "rango_inferior" else str(rec[k]) for k in config.CWP_KEY_FIELDS)


def _group_key(rec, group_by):
    return tuple(rec[g].casefold() if isinstance(rec[g], str) else rec[g] for g in group_by)


def check_escala(entries, group_by, strict):
    """S020-2 (regla de negocio). entries: [(fila, rec)] con rec completo y sin llave duplicada. Se ORDENA por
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


def validate_file(data, catalogs: CurrentWeightedProfitabilityCatalogs):
    """bytes xlsx + catalogos -> (registros: lista de CurrentWeightedProfitabilityHomeLoan, errores).
    Si errores no esta vacia NO se debe cargar nada."""
    fl = config.cwp_flags()
    dec = fl["decimales"]
    valid = config.cwp_valid_columns()
    col_field = config.cwp_column_to_field()
    col_of = {f: c for c, f in col_field.items()}
    try:
        rows = read_rows(data)
    except XlsxError as exc:
        return [], [err("ESTRUCTURA_INVALIDA", str(exc))]
    start = next((i for i, r in enumerate(rows) if any(not is_blank(c) for c in r)), None)
    if start is None:
        return [], [err("ESTRUCTURA_INVALIDA", "El archivo esta vacio")]
    header_row = start + 1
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
        return [], errors
    if len(rows) == start + 1:
        return [], [err("ESTRUCTURA_INVALIDA", "El archivo no tiene registros")]
    idx = {col_field[c]: seen[norm(c)] for c in valid}  # columnas adicionales: se ignoran
    cats = {"segmento": ({norm(s).casefold(): s for s in catalogs.segmentos}, "SEGMENTOS"),
            "linea": ({norm(s).casefold(): s for s in catalogs.lineas}, "LINEAS_CREDITO"),
            "cluster": ({norm(s).casefold(): s for s in catalogs.clusters}, "CLUSTER"),
            "rango_cluster": ({norm(s).casefold(): s for s in catalogs.rangos_cluster}, "RANGO_CLUSTER")}
    limits = {"rango_inferior": (fl["rango_inferior_min"], fl["rango_inferior_max"]),   # S020-5
              "piso": (Decimal(-100), Decimal(100)), "techo": (Decimal(0), Decimal(100)),
              "pond_actual": (Decimal(0), Decimal(100)), "pond_nuevo": (Decimal(0), Decimal(100))}
    records, keys, scale_entries = [], {}, []
    limit = 100
    for n, row in enumerate(rows[start + 1:], start=header_row + 1):
        cells = {f: (row[i] if i < len(row) else None) for f, i in idx.items()}
        if all(is_blank(c) for c in cells.values()):
            continue
        rec, row_errors = {}, []
        for f in config.CWP_FIELDS:
            if is_blank(cells[f]):
                row_errors.append(err("VALOR_AUSENTE", "El campo '%s' es obligatorio" % col_of[f], columna=col_of[f]))
        for f in config.CWP_TEXT_FIELDS:
            if not is_blank(cells[f]):
                text = norm(cells[f])
                catalog, label = cats[f]
                rec[f] = catalog.get(text.casefold())
                if rec[f] is None:
                    rec[f] = text
                    row_errors.append(err("FUERA_DE_CATALOGO", "El valor '%s' de '%s' no existe en %s" % (text, col_of[f], label),
                                          columna=col_of[f]))
        for f in config.CWP_PCT_FIELDS:
            if not is_blank(cells[f]):
                val, e = parse_pct(cells[f], *limits[f], dec)
                if e:
                    row_errors.append(err("VALOR_INVALIDO", "'%s' %s" % (col_of[f], e), columna=col_of[f]))
                else:
                    rec[f] = val
        # S020-3: ponderacion actual + nueva = 100 con tolerancia
        if fl["validar_ponderacion"] and "pond_actual" in rec and "pond_nuevo" in rec:
            total = rec["pond_actual"] + rec["pond_nuevo"]
            if abs(total - 100) > fl["ponderacion_tolerancia"]:
                row_errors.append(err("PONDERACION_NO_SUMA_100",
                                      "La suma de '%s' y '%s' es %s y debe ser 100 (tolerancia %s)"
                                      % (col_of["pond_actual"], col_of["pond_nuevo"], fmt(total), fmt(fl["ponderacion_tolerancia"])),
                                      columna=col_of["pond_actual"]))
        # S020-6 (por confirmar, apagada por defecto)
        if fl["validar_piso_le_techo"] and "piso" in rec and "techo" in rec and rec["piso"] > rec["techo"]:
            row_errors.append(err("PISO_MAYOR_TECHO", "'%s' (%s) no puede ser mayor que '%s' (%s)"
                                  % (col_of["piso"], fmt(rec["piso"]), col_of["techo"], fmt(rec["techo"])), columna=col_of["piso"]))
        dup = False
        if all(k in rec for k in config.CWP_KEY_FIELDS):
            k = tuple(rec[x].casefold() if x in config.CWP_TEXT_FIELDS else rec[x] for x in config.CWP_KEY_FIELDS)
            if k in keys:
                dup = True
                row_errors.append(err("LLAVE_DUPLICADA", DUP_MESSAGE.format(key=key_text(rec))))  # S0: 5 campos
            else:
                keys[k] = n
        if not dup and all(g in rec for g in fl["escala_agrupar_por"]) and "rango_inferior" in rec:
            scale_entries.append((n, rec))
        for e in row_errors:
            e["fila"] = n
        errors += row_errors
        records.append(rec)
        if len(errors) >= limit:
            break
    errors += check_escala(scale_entries, fl["escala_agrupar_por"], fl["escala_estricta"])  # S020-2
    errors.sort(key=lambda e: e["fila"] or 0)
    if len(errors) > limit:
        errors = errors[:limit] + [err("DEMASIADOS_ERRORES", "Se muestran los primeros %d errores" % limit)]
    if not errors and not records:
        return [], [err("ESTRUCTURA_INVALIDA", "El archivo no tiene registros")]
    if errors:
        return [], errors
    return [CurrentWeightedProfitabilityHomeLoan(**r) for r in records], []


class LoadCurrentWeightedProfitabilityHomeLoanParamsUseCase:
    def __init__(self, repository: CurrentWeightedProfitabilityHomeLoanRepository):
        self.repo = repository

    def execute(self, file_bytes, file_name, user):
        records, errors = validate_file(file_bytes, self.repo.get_catalogs())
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
