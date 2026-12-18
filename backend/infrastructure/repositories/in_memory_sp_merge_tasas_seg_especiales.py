"""Doble en memoria de ADMMPP_PR.SP_MERGE_TASAS_SEG_ESPECIALES (db/sql_ola4/11_tasas_segmentos_especiales.sql), sustituto de sandbox
del SP real SP_MERGE_SEGMENTOS_ESPECIALES (TO_114). Reproduce los pasos del SP en el mismo orden, con los MISMOS mensajes y el mismo
contrato de salida (SpLoadResult = ok, message, insertados, actualizados, afectados). Es codigo de pruebas: la verdad es el SQL.
tests/test_sp_contract.py comprueba que cada mensaje de aqui aparece en el archivo SQL.
Pasos que NO aplican a TO_114 (igual que en el SQL): 9 (plazo por producto), 10 y 11 (llave unica no definida, Q-114-1)."""
import json
import re
from datetime import datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from domain.entities.parameters_administration.sp_load_result import SpLoadResult

MSG_JSON = "El contenido recibido no corresponde a un JSON válido."
MSG_EMPTY = "No se encontraron registros para procesar."
MSG_REQUIRED = ("Verifique los campos obligatorios y sus tipos: Segmento especial, Segmento, Destino, Seguro cuota protegida, "
                "Seguro vive la vida, Tasa especial MV (número), Fecha vigencia y Estado.")
MSG_TASA = "La tasa especial MV debe ser mayor o igual a 0."
MSG_NO_SEGMENTOS_ESPECIALES = "Los siguientes segmentos especiales no se encuentran parametrizados: "
MSG_NO_SEGMENTOS = "Los siguientes segmentos no se encuentran parametrizados: "
MSG_NO_DESTINOS = "Los siguientes destinos no se encuentran parametrizados: "

_DEC = re.compile(r"[+-]?(\d+(\.\d*)?|\.\d+)")
_TEXT_FIELDS = (("SegmentoEspecial", "segmento_especial"), ("Segmento", "segmento"), ("Destino", "destino"),
                ("SeguroCuotaProtegida", "seguro_cuota_protegida"), ("SeguroViveLaVida", "seguro_vive_la_vida"),
                ("FechaVigencia", "fecha_vigencia"), ("Estado", "estado"))


def _text(v):
    """NULLIF(LTRIM(RTRIM(x)), '')"""
    if v is None:
        return None
    s = str(v).strip()
    return s or None


def _try_tasa(v):
    """Quita %, coma -> punto, TRY_CONVERT(DECIMAL(9,4)); sin dividir entre 100 (Q-114-2)."""
    s = _text(None if v is None else str(v).replace("%", "").replace(",", "."))
    if s is None or not _DEC.fullmatch(s):
        return None
    try:
        d = Decimal(s).quantize(Decimal("1e-4"), rounding=ROUND_HALF_UP)
    except InvalidOperation:
        return None
    return d if abs(d) < Decimal(10) ** 5 else None   # DECIMAL(9,4) admite 5 enteros


def _fail(msg):
    return SpLoadResult(False, msg)


def _upper(s):
    return s.strip().upper()


def run(items_json, truncate, *, segmentos_especiales, segmentos, destinos, table, now):
    """segmentos_especiales / segmentos / destinos: listas de descripciones activas de los catalogos; table: lista de dicts
    (TBL_TASAS_SEG_ESPECIALES); now: datetime UTC. -> (SpLoadResult, filas_nuevas | None). El llamador reemplaza la tabla solo si ok
    (atomicidad = transaccion)."""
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
        row = {attr: _text(j.get(key)) for key, attr in _TEXT_FIELDS}
        row.update(tasa_especial_mv=_try_tasa(j.get("TasaEspecialMv")), usuario=_text(j.get("UserName")) or "SUSER_SNAME", fecha=date)
        src.append(row)
    # 3. Sin registros
    if not src:
        return _fail(MSG_EMPTY), None
    # 4. Obligatorios y tipos
    if any(r[attr] is None for r in src for attr in [a for _, a in _TEXT_FIELDS] + ["tasa_especial_mv"]):
        return _fail(MSG_REQUIRED), None
    # 5. Rango de la tasa
    if any(r["tasa_especial_mv"] < 0 for r in src):
        return _fail(MSG_TASA), None
    # 6. Mapeo a catalogos: UPPER(LTRIM(RTRIM())); se guarda la descripcion canonica
    def canon(catalog, value):
        return next((c for c in catalog if _upper(c) == _upper(value)), None)
    # 7 y 8. No encontrados (lista unica, ordenada: STRING_AGG ... WITHIN GROUP (ORDER BY))
    for attr, catalog, msg in (("segmento_especial", segmentos_especiales, MSG_NO_SEGMENTOS_ESPECIALES),
                               ("segmento", segmentos, MSG_NO_SEGMENTOS), ("destino", destinos, MSG_NO_DESTINOS)):
        missing = {}
        for r in src:
            if canon(catalog, r[attr]) is None:
                missing.setdefault(_upper(r[attr]), r[attr])
        if missing:
            return _fail(msg + ", ".join(missing[k] for k in sorted(missing))), None
    mapped = [dict(r, segmento_especial=canon(segmentos_especiales, r["segmento_especial"]), segmento=canon(segmentos, r["segmento"]),
                   destino=canon(destinos, r["destino"])) for r in src]
    # 9 a 11. No aplican
    # 12 y 13. Transaccion: TRUNCATE solo tras validar; con truncate = 1 entra todo, con 0 NOT EXISTS sobre las 8 columnas de datos
    cols = [a for _, a in _TEXT_FIELDS] + ["tasa_especial_mv"]
    new = [] if truncate else list(table)
    existing = {tuple(t[c] for c in cols) for t in table} if not truncate else set()
    inserted = 0
    for m in mapped:
        if tuple(m[c] for c in cols) in existing:
            continue
        new.append(dict({c: m[c] for c in cols}, usuario_cargue=m["usuario"], fecha_cargue=m["fecha"]))
        inserted += 1
    # 14. Salida
    return SpLoadResult(True, None, inserted, 0, inserted), new
