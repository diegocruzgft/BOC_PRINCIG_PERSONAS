"""Doble en memoria de un SP_MERGE_VIV_* de cargue: reproduce los 14 pasos del SP real (SP_MERGE_VIV_FACTOR_AJUSTE_FTP) en el mismo
orden, con los mismos mensajes y el mismo contrato de salida (SpLoadResult = ok, message, insertados, actualizados, afectados).
Esta dirigido por el SpSpec del parametro (sp_spec.py), el mismo que usa tools/generar_sql.py para escribir el SQL: la verdad es el
SQL (o el SP real de la BD para VIV_014/015/016); esto es codigo de pruebas. tests/test_sp_contract.py comprueba que cada mensaje
de aqui aparece en el SQL generado y que el orden de los pasos coincide.
Validaciones: devuelven ok=False + message (contadores None), no lanzan. Exito: ok=True, message None, actualizados=0."""
import json
import re
from datetime import datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from domain.entities.parameters_home_loan.sp_load_result import SpLoadResult
from infrastructure.repositories import sp_spec as sp

INT_MAX = 2**31 - 1
BIGINT_MAX = 2**63 - 1
_INT = re.compile(r"[+-]?\d+")
_DEC = re.compile(r"[+-]?(\d+(\.\d*)?|\.\d+)")
_TRUE = {"TRUE", "1", "SI", "SÍ"}
_FALSE = {"FALSE", "0", "NO"}


def _text(v):
    """NULLIF(LTRIM(RTRIM(x)), '')"""
    if v is None:
        return None
    s = str(v).strip()
    return s or None


def _try_int(v, upper):
    """TRY_CONVERT(INT/BIGINT, NULLIF(LTRIM(RTRIM(x)), ''))"""
    s = _text(v)
    if s is None or not _INT.fullmatch(s):
        return None
    n = int(s)
    return n if -upper - 1 <= n <= upper else None


def _try_fraction(v, round4):
    """Quita %, coma -> punto, TRY_CONVERT(DECIMAL(18,12)) y divide entre 100 (queda como fraccion; 12,5 % = 0.125)."""
    s = _text(None if v is None else str(v).replace("%", "").replace(",", "."))
    if s is None or not _DEC.fullmatch(s):
        return None
    try:
        d = Decimal(s).quantize(Decimal("1e-12"), rounding=ROUND_HALF_UP)
    except InvalidOperation:
        return None
    if abs(d) >= Decimal(10) ** 6:  # DECIMAL(18,12) admite 6 enteros
        return None
    d = d / 100
    return d.quantize(Decimal("1e-4"), rounding=ROUND_HALF_UP) if round4 else d


def _try_bool(v):
    s = _text(v)
    if s is None:
        return None
    u = s.upper()
    return True if u in _TRUE else False if u in _FALSE else None


def _shown(f, v):
    """Valor como lo arma CONCAT en el mensaje de llave: Si/No para booleanos, fraccion normalizada, entero tal cual."""
    if f.kind == "bool":
        return "Sí" if v else "No"
    if f.kind == "pct":
        return "0" if v == 0 else format(Decimal(v).normalize(), "f")
    return v


def _sortable(v):
    return v.casefold() if isinstance(v, str) else v


def run(spec, items_json, truncate, *, catalogs, plazos, table, now):
    """catalogs: {nombre de catalogo: [descripciones]}; plazos: {producto: [plazos]} (TBL_PRODUCTO_PLAZOS: NUM_PLAZO 'a;b;c');
    table: filas actuales (dict atributo -> valor canonico, mas 'usuario' y 'fecha'); now: datetime UTC.
    -> (SpLoadResult, filas_nuevas | None). El llamador reemplaza la tabla solo si ok (atomicidad = transaccion)."""
    fail = lambda msg: (SpLoadResult(False, msg), None)  # noqa: E731
    # 1. JSON valido
    try:
        doc = json.loads(items_json) if items_json is not None else None
    except ValueError:
        doc = None
    if not isinstance(doc, (list, dict)):
        return fail(sp.MSG_JSON)
    if isinstance(doc, dict):
        doc = [doc]
    # 2. Staging #src
    src = []
    for j in doc:
        j = j if isinstance(j, dict) else {}
        row = {}
        for f in spec.fields:
            raw = j.get(f.json)
            if f.kind == "catalog":
                row[f.attr] = _text(raw)
            elif f.kind == "int":
                row[f.attr] = _try_int(raw, BIGINT_MAX if f.hi >= sp.INT64_MAX else INT_MAX)
            elif f.kind == "pct":
                row[f.attr] = _try_fraction(raw, f.round4)
            else:
                row[f.attr] = _try_bool(raw)
        if spec.uses_product:
            row["__producto"] = _text(j.get("Producto"))
        raw_date = _text(j.get("ProcessedDate"))
        try:
            row["fecha"] = datetime.fromisoformat(raw_date.rstrip("Z")) if raw_date else now
        except ValueError:
            row["fecha"] = now
        row["usuario"] = _text(j.get("UserName")) or "SUSER_SNAME"
        src.append(row)
    # 3. Archivo sin registros
    if not src:
        return fail(sp.MSG_EMPTY)
    # 4. Obligatorios y tipos (el plazo debe ser > 0)
    for r in src:
        if (any(r[f.attr] is None or (f.is_plazo and r[f.attr] <= 0) for f in spec.fields)
                or (spec.uses_product and r["__producto"] is None)):
            return fail(sp.required_message(spec))
    # 5. Rangos, en el orden de las columnas
    for rule in sp.range_rules(spec):
        if any(rule.violated(r[rule.attr]) for r in src):
            return fail(rule.message)

    # 6. Mapeo a catalogos: UPPER(LTRIM(RTRIM())); se guarda la descripcion canonica del catalogo
    def canon(name, value):
        return next((c for c in catalogs.get(name, []) if c.strip().upper() == value.strip().upper()), None)
    # 7 y 8. No encontrados: lista unica en orden de aparicion (STRING_AGG de DISTINCT)
    checks = ([("__producto", "productos")] if spec.uses_product else [])
    for step in (7, 8):
        step_checks = checks if step == 7 else []
        step_checks = step_checks + [(f.attr, f.catalog) for f in spec.catalog_fields(step)]
        for attr, catalog in step_checks:
            missing = list(dict.fromkeys(r[attr] for r in src if canon(catalog, r[attr]) is None))
            if missing:
                return fail(sp.NOT_FOUND[catalog] + ", ".join(missing))
    mapped = []
    for r in src:
        m = dict(r)
        for f in spec.fields:
            if f.kind == "catalog":
                m[f.attr] = canon(f.catalog, r[f.attr])
        if spec.uses_product:
            m["__producto"] = canon("productos", r["__producto"])
        mapped.append(m)
    # 9. Plazo por producto (TBL_PRODUCTO_PLAZOS: NUM_PLAZO concatenado con ';', separado con STRING_SPLIT)
    pf = next((f for f in spec.fields if f.is_plazo), None)
    if pf is not None:
        prod = (lambda m: m[pf.plazo_con]) if pf.plazo_con else (lambda m: m["__producto"])
        allowed = {p: {_try_int(z, INT_MAX) for z in ";".join(str(x) for x in zs).split(";")} for p, zs in plazos.items()}
        bad = list(dict.fromkeys((prod(m), m[pf.attr]) for m in mapped if m[pf.attr] not in allowed.get(prod(m), set())))
        if bad:
            return fail(sp.plazos_message(bad))
    # 10. Duplicados dentro del archivo: primer duplicado por la llave en el orden de la HU
    key = lambda m: tuple(m[f.attr] for f in spec.keys)  # noqa: E731
    order = lambda k: tuple(_sortable(v) for v in k)  # noqa: E731
    counts = {}
    for m in mapped:
        counts[key(m)] = counts.get(key(m), 0) + 1
    dups = sorted((k for k, n in counts.items() if n > 1), key=order)
    shown = lambda k: {f.attr: _shown(f, v) for f, v in zip(spec.keys, k)}  # noqa: E731
    if dups:
        return fail(sp.dup_file_message(spec, shown(dups[0])))
    # 11. Duplicados contra la tabla (solo si no es reemplazo total; mismo mensaje)
    if not truncate:
        existing = {key(t) for t in table}
        hits = sorted((key(m) for m in mapped if key(m) in existing), key=order)
        if hits:
            return fail(sp.dup_table_message(spec, shown(hits[0])))
    # 12 y 13. Transaccion: TRUNCATE solo tras validar; INSERT con NOT EXISTS
    new = [] if truncate else [dict(t) for t in table]
    present = {key(t) for t in new}
    inserted = 0
    for m in mapped:
        if key(m) not in present:
            rec = {f.attr: (m[f.attr].quantize(Decimal("1e-6"), rounding=ROUND_HALF_UP) if f.kind == "pct" else m[f.attr]) for f in spec.fields}
            rec.update(usuario=m["usuario"], fecha=m["fecha"])
            new.append(rec)
            present.add(key(m))
            inserted += 1
    # 14. Salida
    return SpLoadResult(True, None, inserted, 0, inserted), new
