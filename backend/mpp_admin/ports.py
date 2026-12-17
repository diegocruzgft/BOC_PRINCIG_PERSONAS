"""PUERTO del repositorio de tablas administrables. Las reglas atomicas (unicidad de Descripcion, uso antes de eliminar,
consecutivo) viven DENTRO del repositorio/SP para no depender de una lectura previa (carreras). Adaptadores:
adapters/in_memory.py (sandbox y pruebas) y adapters/sql_server.py (pyodbc, escrito y NO ejecutado)."""
from abc import ABC, abstractmethod


class AdminTableRepository(ABC):
    @abstractmethod
    def list(self, filters, page, page_size):
        """filters: {'descripcion': str|None, 'estado': str|None}. Orden por ID ascendente. -> (lista de dict, total)."""

    @abstractmethod
    def get(self, id_):
        """-> dict o None."""

    @abstractmethod
    def create(self, record, user):
        """ID consecutivo automatico. Lanza AdminError 409 DUPLICADO. Registra auditoria. -> dict creado."""

    @abstractmethod
    def update(self, id_, record, user):
        """Lanza NotFound / AdminError 409 DUPLICADO. Registra auditoria con valor anterior y nuevo. -> dict."""

    @abstractmethod
    def delete(self, id_, user):
        """Solo tablas con deletable. Lanza NotFound / AdminError 409 EN_USO. Registra auditoria."""

    @abstractmethod
    def catalog(self):
        """Opciones para otros parametros (catalog_father): lista de {'id','descripcion'}."""

    @abstractmethod
    def audit(self, page, page_size):
        """-> (lista de dict, total), mas reciente primero."""
