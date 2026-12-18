"""DOBLE DE PRUEBAS de pandas, solo para ejecutar las pruebas donde pandas no esta instalado (support_ola4 lo registra en sys.modules
SOLO si 'import pandas' falla; con pandas real no se usa). Cubre unicamente lo que usan los casos de uso de TO_114/TO_116 y
utils.excel_validator: read_excel(BytesIO, engine), DataFrame.columns/rename/dropna/iterrows/len y pd.isna. Lee con utils.xlsx_reader."""
import math
import types

from utils.xlsx_reader import XlsxError, read_rows

NaN = float("nan")


def isna(v):
    return v is None or (isinstance(v, float) and math.isnan(v))


class DataFrame:
    def __init__(self, columns, rows):
        self.columns = list(columns)
        self._rows = list(rows)  # [(indice, [valores])]

    def __len__(self):
        return len(self._rows)

    def rename(self, columns):
        f = columns if callable(columns) else (lambda c: columns.get(c, c))
        return DataFrame([f(c) for c in self.columns], self._rows)

    def dropna(self, how="any"):
        keep = [(i, r) for i, r in self._rows if not all(isna(v) for v in r)]
        return DataFrame(self.columns, keep)

    def iterrows(self):
        for i, r in self._rows:
            yield i, dict(zip(self.columns, r))  # con columnas repetidas se queda la ultima (no se llega aqui: se validan antes)


def read_excel(io, engine=None):
    try:
        rows = read_rows(io.read() if hasattr(io, "read") else io)
    except XlsxError as exc:
        raise ValueError(str(exc))
    if not rows or not any(c is not None for c in rows[0]):
        raise ValueError("No columns to parse from file")
    header, seen, cols = rows[0], {}, []
    for c in header:
        name = "" if c is None else str(c)
        n = seen.get(name, 0)
        seen[name] = n + 1
        cols.append(name if n == 0 else "%s.%d" % (name, n))
    width = len(cols)
    data = [(i, [(r[j] if j < len(r) and r[j] is not None else NaN) for j in range(width)]) for i, r in enumerate(rows[1:])]
    return DataFrame(cols, data)


def install():
    mod = types.ModuleType("pandas")
    mod.read_excel, mod.isna, mod.DataFrame = read_excel, isna, DataFrame
    import sys
    sys.modules["pandas"] = mod
