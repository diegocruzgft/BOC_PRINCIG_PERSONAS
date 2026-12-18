"""SUSTITUTO DE SANDBOX de utils.text_normalizer.fix_excel_columns del codigo del equipo (no disponible aqui).
Renombra por NOMBRE las columnas del archivo al nombre esperado (sin distinguir mayusculas ni espacios extremos); no reordena ni descarta."""
import unicodedata
from typing import List

from utils.excel_table import ExcelTable


def column_key(name: str) -> str:
    return unicodedata.normalize("NFC", str(name)).strip().casefold()


def fix_excel_columns(df: ExcelTable, expected_columns: List[str]) -> ExcelTable:
    by_key = {column_key(c): c for c in expected_columns}
    return df.with_columns([by_key.get(column_key(c), str(c).strip()) for c in df.columns])
