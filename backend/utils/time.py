"""Sustituto de sandbox de utils.time.get_current_date del equipo (el codigo real no esta en este repositorio)."""
from datetime import datetime, timezone


def get_current_date() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)
