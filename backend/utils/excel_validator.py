"""SUSTITUTO DE SANDBOX de utils.excel_validator.ExcelValidator del codigo del equipo (no disponible aqui). Mismos nombres de metodo que usa
la plantilla; trabaja sobre utils.excel_table.ExcelTable (sustituto de pandas). Validaciones de ESTRUCTURA del archivo (columnas, duplicadas)."""
from typing import List

from utils.errors import AppError
from utils.excel_table import ExcelTable, is_blank
from utils.text_normalizer import column_key


class ExcelValidator:
    @staticmethod
    def normalize_rows(df: ExcelTable, valid_columns: List[str]) -> ExcelTable:
        """Descarta las filas sin ningun dato; conserva el indice original (fila Excel = indice + 2)."""
        kept = [(i, r) for i, r in zip(df.index, df.rows) if any(not is_blank(c) for c in r)]
        return df.with_rows([r for _, r in kept], [i for i, _ in kept])

    @staticmethod
    def validate_columns(df: ExcelTable, valid_columns: List[str]) -> None:
        present = {column_key(c) for c in df.columns}
        missing = [c for c in valid_columns if column_key(c) not in present]
        if missing:
            raise AppError(message="Faltan columnas obligatorias: " + ", ".join(missing) + ".", code="VALIDATION_ERROR", details={"missing_columns": missing})

    @staticmethod
    def validate_no_duplicate_columns(df: ExcelTable) -> None:
        seen, duplicated = set(), []
        for column in (c for c in df.columns if not is_blank(c)):
            key = column_key(column)
            if key in seen and column not in duplicated:
                duplicated.append(column)
            seen.add(key)
        if duplicated:
            raise AppError(message="Hay columnas duplicadas en el archivo: " + ", ".join(duplicated) + ".", code="VALIDATION_ERROR", details={"duplicated_columns": duplicated})

    @staticmethod
    def normalize_columns(df: ExcelTable) -> ExcelTable:
        """Nombres de columna en mayusculas y sin espacios extremos (los casos de uso leen row["SEGMENTO"], row["LÍNEA"], ...)."""
        return df.with_columns([str(c).strip().upper() for c in df.columns])
