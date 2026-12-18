"""Resultado de un SP de cargue (contrato de salida del patron SP_MERGE_VIV_FACTOR_AJUSTE_FTP: una sola fila
ok, message, insertados, actualizados, afectados) mas el dato que agrega el repositorio. Sin SQL ni HTTP.
ok = False -> message trae el motivo y los contadores son None. ok = True -> message es None."""
from dataclasses import dataclass
from typing import Optional


@dataclass
class SpLoadResult:
    ok: bool
    message: Optional[str] = None
    insertados: Optional[int] = None
    actualizados: Optional[int] = None
    afectados: Optional[int] = None
    registros_anteriores: Optional[int] = None   # filas que habia antes del cargue (lo cuenta el repositorio para la auditoria)
