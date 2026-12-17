"""UNICO lugar donde se encienden o apagan las validaciones y reglas "por confirmar" de la Ola 4.
Cada bandera se puede cambiar por variable de entorno (ver .env.example) sin tocar codigo; se leen en cada llamada.
Cada una indica el supuesto (S-code, Kora > supuestos_triage_sf216) que la origina."""
import os


def _on(name, default):
    return os.environ.get(name, default).strip().lower() in ("1", "true", "si", "yes", "on")


def s114_validate_catalogs():
    """S114-3 (POR CONFIRMAR: la tabla de la HU dice N/A): Segmento especial, Segmento y Destino contra catalogos."""
    return _on("OLA4_S114_VALIDATE_CATALOGS", "1")


def s114_require_all_fields():
    """Sin supuesto propio: el molde tiene `skipEmptyCellsValidation`, es decir, por defecto se validan celdas vacias."""
    return _on("OLA4_S114_REQUIRE_ALL_FIELDS", "1")


def s116_dup_ignore_case_and_spaces():
    """S116-1: el duplicado de Codigo no distingue mayusculas ni espacios."""
    return _on("OLA4_S116_DUP_IGNORE_CASE_AND_SPACES", "1")


def s116_require_all_fields():
    """Sin supuesto propio (S116-3: se mantiene lo implementado): el molde valida celdas vacias por defecto."""
    return _on("OLA4_S116_REQUIRE_ALL_FIELDS", "1")


def s117_enforce_role():
    """S117-3: solo el rol Administrador Pricing Personas descarga."""
    return _on("OLA4_S117_ENFORCE_ROLE", "1")


def s117_allowed_role():
    return os.environ.get("OLA4_S117_ALLOWED_ROLE", "Administrador Pricing Personas")


def s117_max_range_months():
    """S117-5 (POR CONFIRMAR): rango maximo en meses. 0 = sin limite."""
    return int(os.environ.get("OLA4_S117_MAX_RANGE_MONTHS", "12"))


def s117_tz_offset_hours():
    """S117-2: hora de Colombia = UTC-5 (sin horario de verano)."""
    return int(os.environ.get("OLA4_S117_TZ_OFFSET_HOURS", "-5"))
