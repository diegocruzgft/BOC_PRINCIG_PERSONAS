"""SUSTITUTO DE SANDBOX de utils.time.get_current_date (existe en el codigo real del banco). Devuelve la fecha y hora actual en UTC, sin zona, sin microsegundos."""
from datetime import datetime, timezone


def get_current_date() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0, tzinfo=None)
