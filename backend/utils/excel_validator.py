"""Sustituto de sandbox de utils.excel_validator.ExcelValidator del equipo (el codigo real no esta en este repositorio).
pandas no esta disponible en el entorno de construccion (sin instalaciones): SandboxFrame hace de DataFrame minimo
(columnas, filas con su indice original, iterrows, acceso por nombre de columna). En el codigo del equipo el caso de uso
recibe un DataFrame de pandas; los metodos usados son los mismos."""
import unicodedata

from utils.errors import AppError
from utils.xlsx_reader import read_rows


def _norm(name) -> str:
    return unicodedata.normalize("NFC", str(name)).strip().casefold()


def _blank(value) -> bool:
    return value is None or (isinstance(value, str) and value.strip() == "")


class SandboxRow:
    def __init__(self, columns, values):
        self._columns = columns
        self._values = values

    def __getitem__(self, name):
        index = self._columns.index(name)
        return self._values[index] if index < len(self._values) else None


class SandboxFrame:
    def __init__(self, columns, raw_rows):
        """raw_rows: lista de (indice, valores); el indice es la posicion de la fila de datos (0 = primera despues del encabezado)."""
        self.columns = list(columns)
        self.raw_rows = list(raw_rows)

    def iterrows(self):
        for index, values in self.raw_rows:
            yield index, SandboxRow(self.columns, values)


def read_excel_frame(file_bytes: bytes) -> SandboxFrame:
    """Primera hoja del .xlsx: la primera fila con contenido es el encabezado. Lanza XlsxError si no es un xlsx legible."""
    rows = read_rows(file_bytes)
    start = next((i for i, row in enumerate(rows) if any(not _blank(c) for c in row)), None)
    if start is None:
        return SandboxFrame([], [])
    columns = ["" if _blank(c) else str(c).strip() for c in rows[start]]
    return SandboxFrame(columns, [(i - start - 1, list(row)) for i, row in enumerate(rows) if i > start])


class ExcelValidator:
    @staticmethod
    def normalize_rows(df: SandboxFrame, valid_columns) -> SandboxFrame:
        """Descarta las filas sin ningun valor en las columnas esperadas (conserva el indice original)."""
        wanted = {_norm(c) for c in valid_columns}
        positions = [i for i, c in enumerate(df.columns) if _norm(c) in wanted]
        kept = [(index, values) for index, values in df.raw_rows if any(i < len(values) and not _blank(values[i]) for i in positions)]
        return SandboxFrame(df.columns, kept)

    @staticmethod
    def validate_columns(df: SandboxFrame, valid_columns) -> None:
        """Faltan columnas esperadas o el archivo no trae registros -> AppError. Las columnas adicionales se ignoran."""
        present = {_norm(c) for c in df.columns}
        missing = [c for c in valid_columns if _norm(c) not in present]
        if missing:
            raise AppError(message="Faltan columnas obligatorias en el archivo: " + ", ".join(missing) + ".", code="VALIDATION_ERROR", details={"missing_columns": missing})
        if not df.raw_rows:
            raise AppError(message="El archivo no tiene registros.", code="VALIDATION_ERROR", details={})

    @staticmethod
    def validate_no_duplicate_columns(df: SandboxFrame) -> None:
        seen, duplicated = set(), []
        for column in df.columns:
            key = _norm(column)
            if key and key in seen and column not in duplicated:
                duplicated.append(column)
            seen.add(key)
        if duplicated:
            raise AppError(message="Hay columnas duplicadas en el archivo: " + ", ".join(duplicated) + ".", code="VALIDATION_ERROR", details={"duplicated_columns": duplicated})

    @staticmethod
    def normalize_columns(df: SandboxFrame) -> SandboxFrame:
        """Nombres de columna en mayusculas y sin espacios sobrantes (el caso de uso lee row["SEGMENTO"])."""
        return SandboxFrame([str(c).strip().upper() for c in df.columns], df.raw_rows)
