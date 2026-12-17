"""PUERTO del repositorio (arquitectura limpia): los casos de uso solo conocen esta interfaz.
Adaptadores: adapters/in_memory.py (sandbox y pruebas) y adapters/sql_server.py (pyodbc, escrito y NO ejecutado).
Cada metodo recibe `param_type` (tipo de parametro, ver specs.py); por defecto el piloto VIV_018 ('opex_vivienda')."""
from abc import ABC, abstractmethod

DEFAULT_TYPE = "opex_vivienda"


class RepositoryError(Exception):
    """Fallo de infraestructura al escribir (la base debe haber quedado sin cambios)."""


class RecordNotFound(Exception):
    """La edicion manual apunta a un registro que no existe (no se crean registros a mano)."""


class ParamRepository(ABC):
    @abstractmethod
    def get_catalogs(self, producto):
        """-> domain.Catalogs vigentes (segmentos, lineas, plazos del producto y demas catalogos)."""

    @abstractmethod
    def replace_all(self, records, user, file_name, param_type=DEFAULT_TYPE):
        """Reemplazo TOTAL en una sola transaccion (todo o nada). -> {'loaded', 'replaced', 'fecha_hora'}.
        Registra la auditoria exitosa. Lanza RepositoryError sin dejar cambios."""

    @abstractmethod
    def log_rejection(self, user, file_name, detail, param_type=DEFAULT_TYPE):
        """Registra un cargue rechazado en la auditoria (no toca los datos)."""

    @abstractmethod
    def query(self, filters, page, page_size, param_type=DEFAULT_TYPE):
        """filters: dict de los campos filtrables (None = sin filtro). Orden ascendente de la HU.
        -> (lista de dict, total)."""

    @abstractmethod
    def get_last_load(self, param_type=DEFAULT_TYPE):
        """-> {'usuario', 'fecha_hora'} de la ultima actualizacion exitosa (cargue o edicion), o None."""

    @abstractmethod
    def get_audit(self, page, page_size, param_type=DEFAULT_TYPE):
        """-> (lista de dict, total), mas reciente primero."""

    def update_record(self, key, changes, user, param_type=DEFAULT_TYPE):
        """Edicion manual de UN registro existente (solo parametros con spec.editable). -> registro actualizado.
        Lanza RecordNotFound si la llave no existe y RepositoryError sin dejar cambios."""
        raise NotImplementedError("este repositorio no soporta edicion manual")


OpexViviendaRepository = ParamRepository  # nombre del piloto
