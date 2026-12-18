"""SUSTITUTO DE SANDBOX de pandas (DataFrame y read_excel) para los casos de uso LoadViv*: el entorno no tiene pandas ni openpyxl.
Tabla minima (columnas + filas + indice de fila de datos desde 0, como pandas) con solo lo que usan ExcelValidator, fix_excel_columns
y los casos de uso: columns, rows, index, iterrows(). La lectura reutiliza utils.xlsx_reader (libreria estandar)."""
from typing import Any, Dict, Iterator, List, Optional, Tuple

from utils.errors import AppError
from utils.xlsx_reader import XlsxError, read_rows


def is_blank(value: Any) -> bool:
    return value is None or (isinstance(value, str) and value.strip() == "")


class ExcelTable:
    def __init__(self, columns: List[str], rows: List[list], index: Optional[List[int]] = None):
        self.columns = list(columns)
        self.rows = [list(r) + [None] * (len(columns) - len(r)) for r in rows]
        self.index = list(index) if index is not None else list(range(len(self.rows)))

    def iterrows(self) -> Iterator[Tuple[int, Dict[str, Any]]]:
        for i, row in zip(self.index, self.rows):
            yield i, dict(zip(self.columns, row))

    def with_columns(self, columns: List[str]) -> "ExcelTable":
        return ExcelTable(columns, self.rows, self.index)

    def with_rows(self, rows: List[list], index: List[int]) -> "ExcelTable":
        return ExcelTable(self.columns, rows, index)


def read_excel(file_bytes: bytes) -> ExcelTable:
    """Primera hoja del libro; la primera fila con datos es el encabezado. Lanza cualquier excepcion si el archivo no se puede leer."""
    try:
        rows = read_rows(file_bytes)
    except XlsxError as error:
        raise AppError(message=str(error), code="PARSE_ERROR")
    start = next((i for i, r in enumerate(rows) if any(not is_blank(c) for c in r)), None)
    if start is None:
        raise AppError(message="El archivo está vacío.", code="PARSE_ERROR")
    header = ["" if is_blank(c) else str(c).strip() for c in rows[start]]
    return ExcelTable(header, rows[start + 1:])
