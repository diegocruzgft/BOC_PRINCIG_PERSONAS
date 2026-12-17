"""PUERTO del repositorio (arquitectura limpia): el caso de uso solo conoce esta interfaz.
Adaptadores: adapters/in_memory.py (sandbox y pruebas) y adapters/sql_server.py (pyodbc, escrito y NO ejecutado)."""
from abc import ABC, abstractmethod


class RepositoryError(Exception):
    """Fallo de infraestructura al escribir (la base debe haber quedado sin cambios)."""


class OpexViviendaRepository(ABC):
    @abstractmethod
    def get_catalogs(self, producto):
        """-> domain.Catalogs vigentes (segmentos, lineas, plazos del producto)."""

    @abstractmethod
    def replace_all(self, records, user, file_name):
        """Reemplazo TOTAL en una sola transaccion (todo o nada). -> {'loaded', 'replaced', 'fecha_hora'}.
        Registra la auditoria exitosa. Lanza RepositoryError sin dejar cambios."""

    @abstractmethod
    def log_rejection(self, user, file_name, detail):
        """Registra un cargue rechazado en la auditoria (no toca los datos)."""

    @abstractmethod
    def query(self, filters, req):
        """filters: dict de los 4 campos de la llave (None = sin filtro). req: paging.PageRequest (page, size, sort,
        direction); el filtro, el orden y la pagina se resuelven en la base (MPP_002). -> (lista de dict, total)."""

    @abstractmethod
    def get_last_load(self):
        """-> {'usuario', 'fecha_hora'} del ultimo cargue exitoso, o None."""

    @abstractmethod
    def get_audit(self, page, page_size):
        """-> (lista de dict, total), mas reciente primero."""


class DepositsRepository(ABC):
    """TO_113: valor unico con historial de cargues (fecha, usuario, valor)."""

    @abstractmethod
    def save(self, value, user):
        """Guarda un valor nuevo (cada guardado queda como un cargue). -> {'usuario','fecha_hora','valor'}."""

    @abstractmethod
    def get_last(self):
        """-> {'usuario','fecha_hora','valor'} del ultimo cargue, o None si no hay cargues."""


class SpecialSegmentsRepository(ABC):
    """TO_115: lectura de la tabla administrable Segmento especial (el CRUD existente no cambia y no se reconstruye aqui)."""

    @abstractmethod
    def query(self, description_filter, req):
        """Filtro 'contiene' sin distinguir mayusculas sobre Descripcion (None = sin filtro); orden y pagina en la base.
        -> (lista de {'id','descripcion'}, total)."""

    @abstractmethod
    def list_all(self):
        """Lista completa para selects, ordenada por Descripcion ascendente. -> lista de {'id','descripcion'}."""
