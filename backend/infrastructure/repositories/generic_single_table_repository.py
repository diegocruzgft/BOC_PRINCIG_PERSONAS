"""GenericSingleTableRepository: repositorio generico de un parametro de VALOR UNICO con historial de cargues en una sola tabla
(p. ej. TO_113 % disponibilidad de depositos actuales). Lee de una vista sin limite de filas (sin TOP): el ultimo cargue es la
primera fila del orden descendente por el atributo de orden (OFFSET 0 FETCH 1, MPP_002) y get_page sirve a cualquier grilla.
Escribe con INSERT parametrizado de las columnas indicadas; las demas (fecha, id) las pone la base. Sin negocio: solo datos."""
from typing import Optional, Tuple

from domain.entities.page_request import PageRequest
from domain.exceptions import RepositoryError
from infrastructure.repositories.parameters_repository import ParametersRepository


class GenericSingleTableRepository(ParametersRepository):
    def __init__(self, table=None, insert_attrs: tuple = (), order_attr: str = "id", **kwargs):
        super().__init__(**kwargs)
        self.table, self.insert_attrs, self.order_attr = table, tuple(insert_attrs), order_attr

    def get_last(self) -> Optional[object]:
        rows, _ = self.get_page({}, PageRequest(1, 1, self.order_attr, "desc"))
        return rows[0] if rows else None

    def save(self, entity) -> object:
        """Inserta un cargue y devuelve el ultimo (el insertado). Lanza RepositoryError sin dejar cambios."""
        cols = ", ".join(self._physical(a) for a in self.insert_attrs)
        marks = ", ".join("?" for _ in self.insert_attrs)
        try:
            with self._connect() as cn:
                cn.cursor().execute("INSERT INTO %s (%s) VALUES (%s)" % (self.table, cols, marks),
                                    tuple(self._db_value(getattr(entity, a)) for a in self.insert_attrs))
        except Exception as exc:
            raise RepositoryError(str(exc))
        return self.get_last()

    @staticmethod
    def _db_value(value):
        return str(value) if hasattr(value, "as_tuple") else value  # Decimal -> texto (sin perdida de precision)

    def get_all(self, filters: dict, req: PageRequest) -> Tuple[list, int]:
        return self.get_page(filters, req)
