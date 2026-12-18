"""SUSTITUTO DE SANDBOX de pandas.DataFrame + pd.read_excel (pandas/openpyxl no estan instalados en el entorno de construccion).
Tabla minima: columnas (con duplicados posibles) y filas con su indice original (0 = primera fila despues del encabezado),
de modo que "fila Excel = indice + 2". Solo lo que usan ExcelValidator, fix_excel_columns y los casos de uso de cargue.
En el codigo real del banco se usa pandas; los casos de uso no cambian."""
from typing import Any, Dict, Iterator, List, Tuple

from utils.xlsx_reader import XlsxError, read_rows


class SandboxFrame:
    def __init__(self, columns: List[Any], rows: List[Tuple[int, List[Any]]]):
        self.columns = columns
        self.rows = rows

    def iterrows(self) -> Iterator[Tuple[int, Dict[Any, Any]]]:
        for index, values in self.rows:
            yield index, {column: (values[i] if i < len(values) else None) for i, column in enumerate(self.columns)}


def read_excel(source, engine: str = "openpyxl") -> SandboxFrame:
    """bytes o archivo .xlsx (engine se ignora: solo compatibilidad con pd.read_excel) -> SandboxFrame (primera hoja; primera fila con datos = encabezado). Lanza ValueError si no es legible o esta vacio."""
    data = source if isinstance(source, (bytes, bytearray)) else source.read()
    try:
        raw = read_rows(data)
    except XlsxError as error:
        raise ValueError(str(error))
    start = next((i for i, r in enumerate(raw) if any(c is not None and str(c).strip() != "" for c in r)), None)
    if start is None:
        raise ValueError("El archivo está vacío.")
    columns = [None if c is None or str(c).strip() == "" else str(c) for c in raw[start]]
    return SandboxFrame(columns, [(i, list(r)) for i, r in enumerate(raw[start + 1:])])
