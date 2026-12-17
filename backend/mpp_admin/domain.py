"""Logica pura de las tablas administrables: normalizacion, validaciones y errores. Sin disco, red ni base."""
import unicodedata

from . import config

ESTADOS = ("Activo", "Inactivo")


class AdminError(Exception):
    """Error de negocio con estado HTTP y codigo estable."""

    def __init__(self, status, code, message, field=None):
        super().__init__(message)
        self.status, self.code, self.message, self.field = status, code, message, field

    def to_dict(self):
        return {"error": self.message, "codigo": self.code, "campo": self.field}


class RepositoryError(Exception):
    """Fallo de infraestructura (la base debe haber quedado sin cambios)."""


class NotFound(AdminError):
    def __init__(self, id_):
        super().__init__(404, "NO_ENCONTRADO", "No existe el registro con ID %s" % id_)


def norm_text(value):
    return unicodedata.normalize("NFC", str(value))


def dup_key(value):
    """Llave de comparacion de Descripcion: sin distinguir mayusculas ni espacios (ver config.FLAGS)."""
    t = norm_text(value)
    t = "".join(t.split()) if config.FLAGS["DUP_IGNORE_ALL_SPACES"] else " ".join(t.split())
    return t.casefold()


def validate_payload(spec, payload):
    """-> dict limpio {'descripcion', ['estado']}. Lanza AdminError 400. El ID nunca se toma del cuerpo (automatico,
    no editable: S100-1 / VIV_023)."""
    if not isinstance(payload, dict):
        raise AdminError(400, "CUERPO_INVALIDO", "Se espera un objeto JSON con los campos del registro")
    desc = payload.get("descripcion")
    if not isinstance(desc, str) or not desc.strip():
        raise AdminError(400, "DESCRIPCION_VACIA", "La descripción es obligatoria", "descripcion")
    desc = norm_text(desc).strip()
    if len(desc) > spec.max_desc:
        raise AdminError(400, "DESCRIPCION_LARGA", "La descripción admite hasta %d caracteres" % spec.max_desc, "descripcion")
    out = {"descripcion": desc}
    if spec.has_estado:
        est = payload.get("estado")
        match = [e for e in ESTADOS if isinstance(est, str) and est.strip().casefold() == e.casefold()]
        if not match:
            raise AdminError(400, "ESTADO_INVALIDO", "El estado es obligatorio y debe ser Activo o Inactivo", "estado")
        out["estado"] = match[0]
    return out


def parse_id(value):
    try:
        n = int(str(value).strip())
    except (TypeError, ValueError):
        raise AdminError(400, "ID_INVALIDO", "El ID debe ser un entero positivo", "id")
    if n < 1 or n > 2**31 - 1:
        raise AdminError(400, "ID_INVALIDO", "El ID debe ser un entero positivo", "id")
    return n


def parse_page(value):
    try:
        page = int(value or 1)
    except (TypeError, ValueError):
        raise AdminError(400, "PAGINA_INVALIDA", "El parametro page debe ser un entero mayor o igual a 1")
    if page < 1:
        raise AdminError(400, "PAGINA_INVALIDA", "El parametro page debe ser un entero mayor o igual a 1")
    return page
