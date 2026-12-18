"""Traduce una entidad de parametro administrable al dict JSON del contrato de la API (neutral: sin reglas de negocio).
Omite la llave de unicidad interna, formatea fechas UTC ISO y presenta estado (bool) como 'Activo'/'Inactivo'."""
import dataclasses
from datetime import datetime

HIDDEN = ("descripcion_llave",)


def iso(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ") if dt else None


def to_public(entity):
    out = {}
    for key, value in dataclasses.asdict(entity).items():
        if key in HIDDEN:
            continue
        if isinstance(value, datetime):
            value = iso(value)
        elif key == "estado":
            value = "Activo" if value else "Inactivo"
        out[key] = value
    return out
