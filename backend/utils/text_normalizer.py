"""SUSTITUTO DE SANDBOX de utils.text_normalizer.fix_excel_columns (existe en el codigo real del banco; se usa POR NOMBRE)."""
import unicodedata

from utils.sandbox_frame import SandboxFrame


def normalize_name(value) -> str:
    return unicodedata.normalize("NFC", str(value)).strip().casefold()


def fix_excel_columns(df: SandboxFrame, expected_columns) -> SandboxFrame:
    """Renombra por nombre (sin distinguir mayusculas ni espacios de los extremos) cada encabezado del Excel al nombre esperado.
    No quita columnas adicionales ni columnas repetidas (eso lo valida ExcelValidator.validate_no_duplicate_columns)."""
    expected = {normalize_name(c): c for c in expected_columns}
    return SandboxFrame([expected.get(normalize_name(c), c) if c is not None else None for c in df.columns], df.rows)
