"""SUSTITUTO DE SANDBOX de utils.excel_validator.ExcelValidator (existe en el codigo real del banco; se usa POR NOMBRE).
Opera sobre utils.sandbox_frame.SandboxFrame. Codigos de error conservados del contrato de la API del sandbox."""
from utils.errors import AppError
from utils.sandbox_frame import SandboxFrame
from utils.text_normalizer import normalize_name


def _blank(value) -> bool:
    return value is None or str(value).strip() == ""


class ExcelValidator:
    @staticmethod
    def normalize_rows(df: SandboxFrame, valid_columns) -> SandboxFrame:
        """Descarta filas totalmente vacias (conserva el indice original) y exige al menos un registro."""
        rows = [(i, v) for i, v in df.rows if not all(_blank(c) for c in v)]
        if not rows:
            raise AppError(message="El archivo no tiene registros.", code="ESTRUCTURA_INVALIDA", details={"valid_columns": list(valid_columns)})
        return SandboxFrame(df.columns, rows)

    @staticmethod
    def validate_columns(df: SandboxFrame, valid_columns) -> None:
        present = {normalize_name(c) for c in df.columns if c is not None}
        for column in valid_columns:
            if normalize_name(column) not in present:
                raise AppError(message=f"Falta la columna obligatoria '{column}'.", code="COLUMNA_FALTANTE", details={"column": column})

    @staticmethod
    def validate_no_duplicate_columns(df: SandboxFrame) -> None:
        seen = set()
        for column in df.columns:
            if column is None:
                continue
            if column in seen:
                raise AppError(message=f"La columna '{column}' está duplicada en el archivo.", code="COLUMNA_DUPLICADA", details={"column": column})
            seen.add(column)

    @staticmethod
    def normalize_columns(df: SandboxFrame) -> SandboxFrame:
        """Encabezados en mayusculas y sin espacios en los extremos (row["LÍNEA"], row["OPEX_EA"])."""
        return SandboxFrame([None if c is None else str(c).strip().upper() for c in df.columns], df.rows)
