"""SUSTITUTO DE SANDBOX de utils.time.get_current_date del backend real (su codigo no esta disponible aqui). Devuelve la fecha y hora
actual en UTC sin zona (como DATETIME2 del sandbox). En el real se reutiliza el existente y se borra este archivo."""
from datetime import datetime, timezone


def get_current_date() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)
