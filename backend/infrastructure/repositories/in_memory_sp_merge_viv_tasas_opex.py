"""Doble en memoria de ADMMPP_PR.SP_MERGE_VIV_TASAS_OPEX (db/sql/05_sp_merge_viv_tasas_opex.sql).
Reproduce los 14 pasos del SP en el mismo orden, con los MISMOS mensajes y el mismo contrato de salida (SpLoadResult =
ok, message, insertados, actualizados, afectados). Es codigo de pruebas: la verdad es el SQL. tests/test_sp_contract.py
comprueba que cada mensaje de aqui aparece en el archivo SQL.
Por replicar en otra rama: cambiar MSG_*, los campos del staging, los catalogos y la llave (KEY / key_message)."""
import json
import re
from datetime import datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from domain.entities.parameters_home_loan.sp_load_result import SpLoadResult

MSG_JSON = "El contenido recibido no corresponde a un JSON válido."
MSG_EMPTY = "No se encontraron registros para procesar."
MSG_REQUIRED = ("Verifique los campos obligatorios y sus tipos: Segmento, Línea, Rango plazo inferior (entero mayor a 0), "
                "Rango monto inferior (entero) y OPEX EA (número o porcentaje).")
MSG_MONTO = "El rango de monto inferior debe ser mayor o igual a 0."
MSG_OPEX_RANGE = "El OPEX EA debe estar entre 0% y 100%."
MSG_OPEX_DECIMALS = "El OPEX EA admite máximo 4 decimales."
MSG_NO_PRODUCTOS = "Los siguientes productos no se encuentran parametrizados: "
MSG_NO_SEGMENTOS = "Los siguientes segmentos no se encuentran parametrizados: "
MSG_NO_LINEAS = "Las siguientes líneas de crédito no se encuentran parametrizadas: "
MSG_PLAZOS = "Existen plazos que no están parametrizados para el producto: "
MSG_DUP = "El registro que intenta cargar ya existe para la llave "   # S0 v2

INT_MAX = 2**31 - 1
BIGINT_MAX = 2**63 - 1
_DEC = re.compile(r"[+-]?(\d+(\.\d*)?|\.\d+)")


def _text(v):
    """NULLIF(LTRIM(RTRIM(x)), '')"""
    if v is None:
        return None
    s = str(v).strip()
    return s or None


def _try_int(v, upper):
    """TRY_CONVERT(INT/BIGINT, TRY_CONVERT(DECIMAL(38,6), NULLIF(LTRIM(RTRIM(x)), ''))) solo si el decimal es entero"""
    s = _text(v)
    if s is None or not _DEC.fullmatch(s):
        return None
    d = Decimal(s)
    if d != d.to_integral_value():   # '60.0' es entero (el backend envia numeros JSON como float); '12.5' no
        return None
    n = int(d)
    return n if -upper - 1 <= n <= upper else None


def _try_fraction(v):
    """Quita %, coma -> punto, TRY_CONVERT(DECIMAL(18,12)) y divide entre 100 (queda como fraccion)."""
    s = _text(None if v is None else str(v).replace("%", "").replace(",", "."))
    if s is None or not _DEC.fullmatch(s):
        return None
    try:
        d = Decimal(s).quantize(Decimal("1e-12"), rounding=ROUND_HALF_UP)
    except InvalidOperation:
        return None
    if abs(d) >= Decimal(10) ** 6:   # DECIMAL(18,12) admite 6 enteros
        return None
    return d / 100


def _key_message(seg, lin, plazo, monto):
    return "%sSegmento=%s, Línea=%s, Rango plazo inferior=%s, Rango monto inferior=%s" % (MSG_DUP, seg, lin, plazo, monto)


def _fail(msg):
    return SpLoadResult(False, msg)


def run(items_json, truncate, *, productos, segmentos, lineas, table, now, producto_default):
    """productos: {descripcion: 'p1;p2;...'} (TBL_PRODUCTOS + TBL_PRODUCTO_PLAZOS); segmentos / lineas: listas de
    descripciones activas; table: lista de dicts (TBL_VIV_TASAS_OPEX, con 'fraction'); now: datetime UTC;
    producto_default: descripcion del producto de Vivienda (TBL_PRODUCTOS, NUM_ID_PRODUCTO = 3 en el SQL) que se usa cuando el JSON no trae Producto.
    -> (SpLoadResult, filas_nuevas | None). El llamador reemplaza la tabla solo si ok (atomicidad = transaccion)."""
    # 1. JSON valido
    try:
        doc = json.loads(items_json) if items_json is not None else None
    except ValueError:
        doc = None
    if not isinstance(doc, (list, dict)):
        return _fail(MSG_JSON), None
    if isinstance(doc, dict):
        doc = [doc]
    # 2. Staging
    src = []
    for j in doc:
        j = j if isinstance(j, dict) else {}
        raw_date = _text(j.get("ProcessedDate"))
        try:
            date = datetime.fromisoformat(raw_date) if raw_date else now
        except ValueError:
            date = now
        src.append({"producto": _text(j.get("Producto")) or producto_default, "segmento": _text(j.get("Segmento")), "linea": _text(j.get("Linea")),
                    "plazo": _try_int(j.get("RangoPlazoInferior"), INT_MAX), "monto": _try_int(j.get("RangoMontoInferior"), BIGINT_MAX),
                    "fraction": _try_fraction(j.get("OpexEa")), "usuario": _text(j.get("UserName")) or "SUSER_SNAME", "fecha": date})
    # 3. Sin registros
    if not src:
        return _fail(MSG_EMPTY), None
    # 4. Obligatorios y tipos (plazo > 0)
    if any(r["producto"] is None or r["segmento"] is None or r["linea"] is None or r["plazo"] is None or r["plazo"] <= 0
           or r["monto"] is None or r["fraction"] is None for r in src):
        return _fail(MSG_REQUIRED), None
    # 5. Rangos
    if any(r["monto"] < 0 for r in src):
        return _fail(MSG_MONTO), None
    if any(r["fraction"] < 0 or r["fraction"] > 1 for r in src):
        return _fail(MSG_OPEX_RANGE), None
    if any(r["fraction"].quantize(Decimal("1e-6"), rounding=ROUND_HALF_UP) != r["fraction"] for r in src):
        return _fail(MSG_OPEX_DECIMALS), None
    # 6. Mapeo a catalogos: UPPER(LTRIM(RTRIM())); se guarda la descripcion canonica
    def canon(catalog, value):
        return next((c for c in catalog if c.strip().upper() == value.strip().upper()), None)
    # 7 y 8. No encontrados (lista unica, en orden de aparicion)
    for field, catalog, msg in (("producto", list(productos), MSG_NO_PRODUCTOS), ("segmento", segmentos, MSG_NO_SEGMENTOS),
                                ("linea", lineas, MSG_NO_LINEAS)):
        missing = list(dict.fromkeys(r[field] for r in src if canon(catalog, r[field]) is None))
        if missing:
            return _fail(msg + ", ".join(missing)), None
    mapped = [dict(r, producto=canon(list(productos), r["producto"]), segmento=canon(segmentos, r["segmento"]),
                   linea=canon(lineas, r["linea"])) for r in src]
    # 9. Plazo por producto (NUM_PLAZO concatenado con ';')
    bad = list(dict.fromkeys("%s - plazo %d" % (m["producto"], m["plazo"]) for m in mapped
                             if m["plazo"] not in {_try_int(z, INT_MAX) for z in productos[m["producto"]].split(";")}))
    if bad:
        return _fail(MSG_PLAZOS + ", ".join(bad)), None
    # 10. Duplicados en el archivo (primer duplicado en el orden Segmento, Linea, plazo, monto)
    key = lambda m: (m["segmento"], m["linea"], m["plazo"], m["monto"])
    counts = {}
    for m in mapped:
        counts[key(m)] = counts.get(key(m), 0) + 1
    dups = sorted(k for k, n in counts.items() if n > 1)
    if dups:
        return _fail(_key_message(*dups[0])), None
    # 11. Duplicados contra la tabla (solo si no es reemplazo total)
    if not truncate:
        existing = {(t["segmento"], t["linea"], t["plazo"], t["monto"]) for t in table}
        hits = sorted(key(m) for m in mapped if key(m) in existing)
        if hits:
            return _fail(_key_message(*hits[0])), None
    # 12 y 13. Transaccion: TRUNCATE solo tras validar; INSERT con NOT EXISTS
    new = [] if truncate else list(table)
    inserted = 0
    present = {(t["segmento"], t["linea"], t["plazo"], t["monto"]) for t in new}
    for m in mapped:
        if key(m) not in present:
            new.append({"segmento": m["segmento"], "linea": m["linea"], "plazo": m["plazo"], "monto": m["monto"],
                        "fraction": m["fraction"], "usuario": m["usuario"], "fecha": m["fecha"]})
            present.add(key(m))
            inserted += 1
    # 14. Salida
    return SpLoadResult(True, None, inserted, 0, inserted), new
