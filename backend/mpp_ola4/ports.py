"""PUERTO del repositorio de la Ola 4. Adaptador: adapters/in_memory.py. (No se escribio adaptador SQL: ver docs/ola4)."""
from abc import ABC, abstractmethod


class RepositoryError(Exception):
    """Fallo de infraestructura al escribir (la base debe haber quedado sin cambios)."""


class Ola4Repository(ABC):
    @abstractmethod
    def get_catalog(self, name):
        """-> lista de valores vigentes del catalogo (special_segments_admin, segments_catalog, destinations_catalog...)."""

    @abstractmethod
    def replace_all(self, param_type, records, user, file_name):
        """BORRA TODO y guarda los nuevos en una sola transaccion (todo o nada).
        -> {'loaded','replaced','fecha_hora'}. Lanza RepositoryError sin dejar cambios."""

    @abstractmethod
    def log_rejection(self, param_type, user, file_name, detail):
        """Registra un cargue rechazado (no toca los datos)."""

    @abstractmethod
    def query(self, param_type, filters, page, page_size):
        """Orden = config.PARAMS[param_type]['sort_fields'] ascendente. -> (lista de dict, total)."""

    @abstractmethod
    def get_last_load(self, param_type):
        """-> {'usuario','fecha_hora'} del ultimo cargue exitoso o None."""

    # --- TO_117: historico de parametros de valor unico (en el real: tablas TBL_* y endpoint get-audit) ---
    @abstractmethod
    def add_value(self, param_type, producto, usuario, valor, fecha_utc):
        """Registra un valor cargado (lo usan las pruebas y el sandbox; en el real lo escribe el guardado existente)."""

    @abstractmethod
    def get_values(self, param_type, desde_utc, hasta_utc):
        """Valores con desde_utc <= fecha_cargue < hasta_utc (datetime UTC naive o aware), del MAS RECIENTE al MAS ANTIGUO.
        -> lista de dict {producto, usuario, fecha_utc, valor}."""
