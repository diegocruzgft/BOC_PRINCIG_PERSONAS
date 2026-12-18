"""Sustituto de sandbox de utils.text_normalizer.fix_excel_columns del equipo (el codigo real no esta en este
repositorio). Se usa por nombre, como en el codigo del equipo."""
import unicodedata

from utils.excel_validator import SandboxFrame


def _key(name) -> str:
    return unicodedata.normalize("NFC", str(name)).strip().casefold()


def fix_excel_columns(df: SandboxFrame, expected_columns) -> SandboxFrame:
    """Renombra, por nombre, las columnas del archivo que coinciden con una esperada sin distinguir mayusculas,
    tildes mal compuestas ni espacios sobrantes. Las demas columnas no se tocan."""
    expected = {_key(c): c for c in expected_columns}
    return SandboxFrame([expected.get(_key(c), c) for c in df.columns], df.raw_rows)
