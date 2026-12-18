"""Doble en memoria de ADMMPP_PR.SP_MERGE_VIV_TASAS_RNTB_PND_CT (db/sql/24_sp_merge_viv_tasas_rntb_pnd_ct.sql).
Reproduce los 14 pasos del SP en el mismo orden, con los MISMOS mensajes y el mismo contrato de salida (SpLoadResult =
ok, message, insertados, actualizados, afectados). Es codigo de pruebas: la verdad es el SQL. tests/test_sp_contract_rp_actual.py
comprueba que cada mensaje de aqui aparece en el archivo SQL. El paso 9 (plazo por producto) no aplica a esta HU."""
import json
import re
from datetime import datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from domain.entities.parameters_home_loan.sp_load_result import SpLoadResult

MSG_JSON = "El contenido recibido no corresponde a un JSON válido."
MSG_EMPTY = "No se encontraron registros para procesar."
MSG_REQUIRED = ("Verifique los campos obligatorios y sus tipos: Segmento, Línea, Rango inferior RP actual, Clúster, Rango clúster, "
                "Piso RP actual, Techo RP actual y los parámetros de ponderación del portafolio actual y nuevo (números o porcentajes).")
MSG_RANGO = "El rango inferior de RP actual debe estar entre -9999999999% y 100%."
MSG_PISO = "El piso de RP actual debe estar entre -100% y 100%."
MSG_TECHO = "El techo de RP actual debe estar entre 0% y 100%."
MSG_POND = "Los parámetros de ponderación del portafolio deben estar entre 0% y 100%."
MSG_DECIMALS = "Los valores porcentuales admiten máximo 4 decimales."
MSG_NO_SEGMENTOS = "Los siguientes segmentos no se encuentran parametrizados: "
MSG_NO_LINEAS = "Las siguientes líneas de crédito no se encuentran parametrizadas: "
MSG_NO_CLUSTERS = "Los siguientes clústeres no se encuentran parametrizados: "
MSG_NO_RANGOS_CLUSTER = "Los siguientes rangos de clúster no se encuentran parametrizados: "
MSG_DUP = "El registro que intenta cargar ya existe para la llave "   # S0 v2

_DEC = re.compile(r"[+-]?(\d+(\.\d*)?|\.\d+)")
KEY = ("segmento", "linea", "rango", "cluster", "rango_cluster")


def _text(v):
    """NULLIF(LTRIM(RTRIM(x)), '')"""
    if v is None:
        return None
    s = str(v).strip()
    return s or None


def _try_fraction(v):
    """Quita %, coma -> punto, TRY_CONVERT(DECIMAL(24,12)) y divide entre 100 (queda como fraccion)."""
    s = _text(None if v is None else str(v).replace("%", "").replace(",", "."))
    if s is None or not _DEC.fullmatch(s):
        return None
    try:
        d = Decimal(s).quantize(Decimal("1e-12"), rounding=ROUND_HALF_UP)
    except InvalidOperation:
        return None
    if abs(d) >= Decimal(10) ** 12:   # DECIMAL(24,12) admite 12 enteros
        return None
    return d / 100


def fmt_pct(fraction):
    """FORMAT(fraccion * 100, '0.####', 'en-US'): sin ceros sobrantes."""
    d = (fraction * 100).quantize(Decimal("1e-4"), rounding=ROUND_HALF_UP)
    out = format(d, "f")
    if "." in out:
        out = out.rstrip("0").rstrip(".")
    return "0" if out in ("-0", "") else out


def _key_message(seg, lin, rango, cl, rc):
    return "%sSegmento=%s, Línea=%s, Rango inferior RP actual=%s, Clúster=%s, Rango clúster=%s" % (
        MSG_DUP, seg, lin, fmt_pct(rango), cl, rc)


def _fail(msg):
    return SpLoadResult(False, msg)


def run(items_json, truncate, *, segmentos, lineas, clusters, rangos_cluster, table, now):
    """segmentos / lineas / clusters / rangos_cluster: listas de descripciones activas; table: lista de dicts
    (TBL_VIV_TASAS_RENTAB_POND_ACT con porcentajes como fraccion); now: datetime UTC.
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
        src.append({"segmento": _text(j.get("Segmento")), "linea": _text(j.get("Linea")),
                    "rango": _try_fraction(j.get("RangoInferiorRpActual")), "cluster": _text(j.get("Cluster")),
                    "rango_cluster": _text(j.get("RangoCluster")), "piso": _try_fraction(j.get("PisoRpActual")),
                    "techo": _try_fraction(j.get("TechoRpActual")), "pond_actual": _try_fraction(j.get("PondPortafolioActual")),
                    "pond_nuevo": _try_fraction(j.get("PondPortafolioNuevo")),
                    "usuario": _text(j.get("UserName")) or "SUSER_SNAME", "fecha": date})
    # 3. Sin registros
    if not src:
        return _fail(MSG_EMPTY), None
    # 4. Obligatorios y tipos
    if any(r[f] is None for r in src for f in ("segmento", "linea", "rango", "cluster", "rango_cluster", "piso", "techo",
                                                "pond_actual", "pond_nuevo")):
        return _fail(MSG_REQUIRED), None
    # 5. Rangos (fraccion) y decimales
    if any(r["rango"] < Decimal("-99999999.99") or r["rango"] > 1 for r in src):
        return _fail(MSG_RANGO), None
    if any(r["piso"] < -1 or r["piso"] > 1 for r in src):
        return _fail(MSG_PISO), None
    if any(r["techo"] < 0 or r["techo"] > 1 for r in src):
        return _fail(MSG_TECHO), None
    if any(r[f] < 0 or r[f] > 1 for r in src for f in ("pond_actual", "pond_nuevo")):
        return _fail(MSG_POND), None
    if any(r[f].quantize(Decimal("1e-6"), rounding=ROUND_HALF_UP) != r[f]
           for r in src for f in ("rango", "piso", "techo", "pond_actual", "pond_nuevo")):
        return _fail(MSG_DECIMALS), None

    # 6. Mapeo a catalogos: UPPER(LTRIM(RTRIM())); se guarda la descripcion canonica
    def canon(catalog, value):
        return next((c for c in catalog if c.strip().upper() == value.strip().upper()), None)
    # 7 y 8. No encontrados (lista unica, en orden de aparicion)
    for field, catalog, msg in (("segmento", segmentos, MSG_NO_SEGMENTOS), ("linea", lineas, MSG_NO_LINEAS),
                                ("cluster", clusters, MSG_NO_CLUSTERS), ("rango_cluster", rangos_cluster, MSG_NO_RANGOS_CLUSTER)):
        missing = list(dict.fromkeys(r[field] for r in src if canon(catalog, r[field]) is None))
        if missing:
            return _fail(msg + ", ".join(missing)), None
    mapped = [dict(r, segmento=canon(segmentos, r["segmento"]), linea=canon(lineas, r["linea"]),
                   cluster=canon(clusters, r["cluster"]), rango_cluster=canon(rangos_cluster, r["rango_cluster"])) for r in src]
    # 9. Plazo por producto: no aplica a esta HU
    # 10. Duplicados en el archivo (primer duplicado en el orden de la llave)
    key = lambda m: tuple(m[k] for k in KEY)
    counts = {}
    for m in mapped:
        counts[key(m)] = counts.get(key(m), 0) + 1
    dups = sorted(k for k, n in counts.items() if n > 1)
    if dups:
        return _fail(_key_message(*dups[0])), None
    # 11. Duplicados contra la tabla (solo si no es reemplazo total)
    if not truncate:
        existing = {key(t) for t in table}
        hits = sorted(key(m) for m in mapped if key(m) in existing)
        if hits:
            return _fail(_key_message(*hits[0])), None
    # 12 y 13. Transaccion: TRUNCATE solo tras validar; INSERT con NOT EXISTS
    new = [] if truncate else list(table)
    inserted = 0
    present = {key(t) for t in new}
    for m in mapped:
        if key(m) not in present:
            new.append({k: m[k] for k in KEY + ("piso", "techo", "pond_actual", "pond_nuevo", "usuario", "fecha")})
            present.add(key(m))
            inserted += 1
    # 14. Salida
    return SpLoadResult(True, None, inserted, 0, inserted), new
