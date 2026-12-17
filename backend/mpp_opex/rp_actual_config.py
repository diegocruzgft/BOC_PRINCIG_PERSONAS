"""Configuracion del tipo de parametro RP Actual Vivienda (HU-VIV_020). Mismo patron del molde que el piloto:
CONFIG_JSON_<TIPO> con VALID_COLUMNS + VIEWS_BY_PARAM_TYPE.

UNICO LUGAR PARA ACTIVAR/DESACTIVAR las validaciones "por confirmar" (S020-2, S020-5, S020-6): ver flags().
Cada bandera se puede sobreescribir con la variable de entorno RP_ACTUAL_FLAGS_JSON (JSON parcial), p. ej.
  RP_ACTUAL_FLAGS_JSON='{"escala_estricta": false, "validar_piso_le_techo": true}'
Se leen en cada llamada (no al importar) para que las pruebas puedan cambiarlas."""
import json
import os
from decimal import Decimal

PARAM_TYPE = "rp_actual_vivienda"  # NO_DEFINIDO: nombre del tipo (el real equivalente de LI es 'cwp')
PAGE_SIZE = 10  # CA3 (fijo)

# Nombres exactos de la HU. Equivalentes a CONFIG_JSON_CWP de Libre Inversion mas Linea (S020-4).
_DEFAULT_CONFIG = {
    "VALID_COLUMNS": ["Segmento", "Línea", "Rango_inferior_RP_actual", "Clúster", "Rango_cluster", "Piso_RP_actual",
                      "Techo_RP_actual", "Parametro_ponderacion_portafolio_actual",
                      "Parametro_ponderacion_portafolio_nuevo"],
}
FIELDS = ("segmento", "linea", "rango_inferior", "cluster", "rango_cluster", "piso", "techo", "pond_actual", "pond_nuevo")
KEY_FIELDS = ("segmento", "linea", "rango_inferior", "cluster", "rango_cluster")  # CA2 (S0 usa estos 5 valores)
TEXT_FIELDS = ("segmento", "linea", "cluster", "rango_cluster")
PCT_FIELDS = ("rango_inferior", "piso", "techo", "pond_actual", "pond_nuevo")

DEFAULT_FLAGS = {
    # S020-2 (POR CONFIRMAR): rechazar si un Rango_inferior_RP_actual se repite dentro del grupo de escala.
    # false = se permite repetir (la escala solo se ordena, no se rechaza nada).
    "escala_estricta": True,
    # S020-2 literal: la escala se evalua dentro de cada Clúster y Rango_cluster. Se puede ampliar el grupo con
    # "segmento" y/o "linea" si el negocio dice que la escala es por Segmento+Línea+Clúster+Rango_cluster (pregunta abierta).
    "escala_agrupar_por": ["cluster", "rango_cluster"],
    # S020-3: ponderacion actual + nueva = 100 (en puntos porcentuales) con tolerancia 0,0001.
    "validar_ponderacion": True,
    "ponderacion_tolerancia": "0.0001",
    # S020-5 (POR CONFIRMAR): rango aceptado de Rango_inferior_RP_actual, tal como esta en la HU.
    "rango_inferior_min": "-9999999999",
    "rango_inferior_max": "100",
    # S020-6 (POR CONFIRMAR): NO se agrega Piso <= Techo. Poner true para activarla.
    "validar_piso_le_techo": False,
    "decimales": 4,
}


def flags():
    out = dict(DEFAULT_FLAGS)
    raw = os.environ.get("RP_ACTUAL_FLAGS_JSON")
    if raw:
        out.update(json.loads(raw))
    out["ponderacion_tolerancia"] = Decimal(str(out["ponderacion_tolerancia"]))
    out["rango_inferior_min"] = Decimal(str(out["rango_inferior_min"]))
    out["rango_inferior_max"] = Decimal(str(out["rango_inferior_max"]))
    return out


def valid_columns():
    raw = os.environ.get("CONFIG_JSON_RP_ACTUAL_VIVIENDA")
    return (json.loads(raw) if raw else _DEFAULT_CONFIG)["VALID_COLUMNS"]


CONFIG_JSON_RP_ACTUAL_VIVIENDA = {"VALID_COLUMNS": valid_columns()}

# Vista de la grilla por tipo de parametro (patron VIEWS_BY_PARAM_TYPE del backend real)
VIEWS_BY_PARAM_TYPE = {PARAM_TYPE: "ADMMPP.VW_RP_ACTUAL_VIVIENDA"}


def column_to_field():
    return dict(zip(valid_columns(), FIELDS))
