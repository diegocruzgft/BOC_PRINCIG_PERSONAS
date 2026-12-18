"""SUSTITUTO DE SANDBOX de utils.time.get_current_date del codigo del equipo (no disponible aqui): fecha y hora actual en UTC, sin zona."""
from datetime import datetime, timezone


def get_current_date() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0, tzinfo=None)
