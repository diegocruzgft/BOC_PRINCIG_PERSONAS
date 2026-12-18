"""Doble en memoria de ADMMPP_PR.SP_MERGE_PLANTA_COMERCIAL (db/sql_ola4/12_planta_comercial.sql), sustituto de sandbox del SP real
SP_INSERT_PLANTA_COMERCIAL (TO_116). Mismos pasos, mensajes y contrato de salida que el SQL (SpLoadResult). Es codigo de pruebas: la
verdad es el SQL; tests/test_sp_contract.py comprueba que cada mensaje de aqui aparece en el archivo SQL.
Pasos que NO aplican a TO_116 (igual que en el SQL): 5 a 9 y 11. Mensaje de duplicado = el REAL del SP existente (no es S0 v2)."""
import json
from datetime import datetime

from domain.entities.parameters_administration.sp_load_result import SpLoadResult

MSG_JSON = "El contenido recibido no corresponde a un JSON válido."
MSG_EMPTY = "No se encontraron registros para procesar."
MSG_REQUIRED = "Verifique los campos obligatorios: Código del comercial, Usuario comercial originador y Zona comercial."
MSG_DUP = "El archivo contiene códigos comerciales duplicados."   # mensaje real de SP_INSERT_PLANTA_COMERCIAL


def _text(v):
    """NULLIF(LTRIM(RTRIM(x)), '')"""
    if v is None:
        return None
    s = str(v).strip()
    return s or None


def code_key(codigo):
    """UPPER(REPLACE(REPLACE(REPLACE(x, ' ', ''), CHAR(9), ''), CHAR(160), '')): sin mayusculas ni espacios (S116-1)."""
    return codigo.replace(" ", "").replace("\t", "").replace(" ", "").upper()


def _fail(msg):
    return SpLoadResult(False, msg)


def run(items_json, truncate, *, table, now):
    """table: lista de dicts (TBL_PLANTA_COMERCIAL); now: datetime UTC. -> (SpLoadResult, filas_nuevas | None).
    El llamador reemplaza la tabla solo si ok."""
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
        src.append({"codigo": _text(j.get("Codigo")), "usuario_comercial_originador": _text(j.get("UsuarioComercialOriginador")),
                    "zona_comercial": _text(j.get("ZonaComercial")), "usuario": _text(j.get("UserName")) or "SUSER_SNAME", "fecha": date})
    # 3. Sin registros
    if not src:
        return _fail(MSG_EMPTY), None
    # 4. Obligatorios
    if any(r["codigo"] is None or r["usuario_comercial_originador"] is None or r["zona_comercial"] is None for r in src):
        return _fail(MSG_REQUIRED), None
    # 5 a 9. No aplican
    # 10. Duplicados dentro del archivo (mensaje real del SP existente)
    keys = [code_key(r["codigo"]) for r in src]
    if len(set(keys)) < len(keys):
        return _fail(MSG_DUP), None
    # 11. No aplica
    # 12 y 13. Transaccion: TRUNCATE solo tras validar; INSERT con NOT EXISTS sobre el Codigo normalizado
    new = [] if truncate else list(table)
    present = {code_key(t["codigo"]) for t in new}
    inserted = 0
    for r, k in zip(src, keys):
        if k in present:
            continue
        new.append({"codigo": r["codigo"], "usuario_comercial_originador": r["usuario_comercial_originador"],
                    "zona_comercial": r["zona_comercial"], "usuario_cargue": r["usuario"], "fecha_cargue": r["fecha"]})
        present.add(k)
        inserted += 1
    # 14. Salida
    return SpLoadResult(True, None, inserted, 0, inserted), new
