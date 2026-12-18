"""Excepciones compartidas por las capas (sin dependencias)."""


class RepositoryError(Exception):
    """Fallo de acceso a datos al escribir (la base debe haber quedado sin cambios)."""


class InvalidRequest(Exception):
    """Solicitud mal formada (parametros, archivo); la API la traduce a HTTP 400."""


class RecordNotFound(Exception):
    """La edicion manual apunta a un registro que no existe (no se crean registros a mano)."""
