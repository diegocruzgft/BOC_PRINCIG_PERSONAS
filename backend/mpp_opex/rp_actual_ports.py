"""PUERTO del repositorio de RP Actual Vivienda. Mismas operaciones que ports.OpexViviendaRepository; cambian solo los
catalogos (RpCatalogs: segmentos, lineas, clusters, rangos_cluster) y los 4 filtros de texto (segmento, linea, cluster,
rango_cluster). Adaptadores: adapters/in_memory_rp_actual.py y adapters/sql_server_rp_actual.py (escrito, NO ejecutado)."""
from abc import ABC, abstractmethod


class RpActualRepository(ABC):
    @abstractmethod
    def get_catalogs(self, producto):
        """-> rp_actual_domain.RpCatalogs vigentes."""

    @abstractmethod
    def replace_all(self, records, user, file_name):
        """Reemplazo TOTAL en una transaccion. -> {'loaded', 'replaced', 'fecha_hora'}. Lanza ports.RepositoryError."""

    @abstractmethod
    def log_rejection(self, user, file_name, detail):
        """Audita un cargue rechazado."""

    @abstractmethod
    def query(self, filters, page, page_size):
        """filters: segmento, linea, cluster, rango_cluster (None = sin filtro). -> (lista de dict, total)."""

    @abstractmethod
    def get_last_load(self):
        """-> {'usuario', 'fecha_hora'} o None."""

    @abstractmethod
    def get_audit(self, page, page_size):
        """-> (lista de dict, total), mas reciente primero."""
