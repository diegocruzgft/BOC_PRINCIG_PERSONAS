"""Doble de pruebas del FileLoadControlRepository: control de cargues e historico de valores en memoria (sandbox y pruebas).
Misma interfaz que file_load_control_repository.py. Con seed_history=True arranca con historico FICTICIO determinista de TO_117."""
import threading
from dataclasses import replace
from datetime import datetime, timezone

import config
from domain.entities.parameters_administration.file_load_control import FileLoadControl
from domain.entities.parameters_administration.parameter_value_audit import ParameterValueAudit
from infrastructure.repositories.file_load_control_repository import FileLoadControlRepository


def _now():
    return datetime.now(timezone.utc).replace(microsecond=0, tzinfo=None)  # UTC sin zona, como DATETIME2


def _naive_utc(dt):
    return dt.astimezone(timezone.utc).replace(tzinfo=None) if dt.tzinfo else dt


def seed_history_entries():
    """Historico FICTICIO y determinista para el sandbox: (param_type, producto, usuario, valor, fecha UTC).
    Incluye cargues cerca de la medianoche UTC para ver el cambio a hora de Colombia (UTC-5)."""
    out = []
    for i, (pt, productos) in enumerate(config.HISTORY_PARAMS_PRODUCTS.items()):
        for producto in productos:
            for k, (mes, dia, hora) in enumerate([(1, 15, 14), (2, 28, 3), (3, 2, 3), (3, 2, 12), (6, 30, 20), (9, 1, 4), (12, 10, 18)]):
                out.append((pt, producto, "usuario.ficticio%d" % (1 + (i + k) % 3), round(1.0 + 0.5 * i + 0.25 * k, 2),
                            datetime(2026, mes, dia, hora, 30, 0)))
    return out


class InMemoryFileLoadControlRepository(FileLoadControlRepository):
    def __init__(self, clock=_now, seed_history=False):
        self.clock = clock
        self._seed_history = seed_history
        self._lock = threading.Lock()
        self._loads, self._values = [], []
        self.reset()

    def reset(self):
        with self._lock:
            self._loads = []
            self._values = []
            if self._seed_history:
                for e in seed_history_entries():
                    self._values.append((e[0], ParameterValueAudit(producto=e[1], usuario=e[2], fecha_cargue=e[4], valor=e[3])))

    def log_load(self, control):
        with self._lock:
            self._loads.append(replace(control, fecha_hora=control.fecha_hora or self.clock(),
                                       detalle=(control.detalle or None) and control.detalle[:2000]))

    def get_last_load(self, param_type):
        with self._lock:
            ok = [c for c in self._loads if c.param_type == param_type and c.resultado == "EXITOSO"]
        return replace(ok[-1]) if ok else None

    def get_loads(self, param_type):
        """Solo pruebas: todos los cargues registrados del tipo, en orden de registro."""
        with self._lock:
            return [replace(c) for c in self._loads if c.param_type == param_type]

    def add_value(self, param_type, producto, usuario, valor, fecha_cargue):
        """Solo sandbox y pruebas: en el real el guardado existente del parametro escribe el valor."""
        with self._lock:
            self._values.append((param_type, ParameterValueAudit(producto, usuario, _naive_utc(fecha_cargue), valor)))

    def get_audit(self, param_type, desde_utc, hasta_utc):
        with self._lock:
            rows = [(i, v) for i, (pt, v) in enumerate(self._values) if pt == param_type and desde_utc <= v.fecha_cargue < hasta_utc]
        rows.sort(key=lambda iv: (iv[1].fecha_cargue, iv[0]), reverse=True)  # mas reciente primero; empate: el ultimo registrado primero
        return [replace(v) for _, v in rows]
