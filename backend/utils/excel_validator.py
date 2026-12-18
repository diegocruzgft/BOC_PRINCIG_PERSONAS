"""SUSTITUTO DE SANDBOX de ExcelValidator y fix_excel_columns del backend real (su codigo no esta disponible aqui). Mismas firmas que usa
la plantilla de cargue; solo usa la API comun de pandas (columns, rename, dropna, iterrows, len). En el real se reutilizan los
existentes y se borra este archivo."""
import re
import unicodedata

from utils.errors import AppError


def _norm(name):
    return unicodedata.normalize("NFC", str(name)).strip()


def _key(name):
    return _norm(name).casefold()


def _base(name):
    """pandas renombra una columna repetida 'A' como 'A.1': se devuelve el nombre base."""
    return re.sub(r"\.\d+$", "", _norm(name))


def fix_excel_columns(df, expected_columns):
    """Renombra las columnas del Excel al nombre esperado (sin importar mayusculas ni espacios) y deshace el sufijo '.N' que pandas
    agrega a las columnas repetidas, para que validate_no_duplicate_columns las detecte. Las columnas no esperadas no se tocan."""
    expected = {_key(c): c for c in expected_columns}

    def rename(col):
        base = _base(col)
        if _key(col) in expected:
            return expected[_key(col)]
        if _key(base) in expected and base != _norm(col):
            return expected[_key(base)]
        return col
    return df.rename(columns=rename)


class ExcelValidator:
    @staticmethod
    def normalize_rows(df, valid_columns):
        """Quita las filas totalmente vacias; conserva el indice original (fila Excel = indice + 2)."""
        return df.dropna(how="all")

    @staticmethod
    def validate_columns(df, valid_columns):
        present = {_key(_base(c)) for c in df.columns}
        missing = [c for c in valid_columns if _key(c) not in present]
        if missing:
            raise AppError(message="Faltan columnas obligatorias: %s." % ", ".join(missing), code="VALIDATION_ERROR",
                           details={"missing_columns": missing})
        if len(df) == 0:
            raise AppError(message="El archivo no tiene registros.", code="VALIDATION_ERROR")

    @staticmethod
    def validate_no_duplicate_columns(df):
        seen, dups = set(), []
        for c in df.columns:
            k = _key(c)
            if k in seen and _norm(c) not in dups:
                dups.append(_norm(c))
            seen.add(k)
        if dups:
            raise AppError(message="Columnas duplicadas en el archivo: %s." % ", ".join(dups), code="VALIDATION_ERROR",
                           details={"duplicate_columns": dups})

    @staticmethod
    def normalize_columns(df):
        return df.rename(columns=_norm)
