"""Genera los 6 Excel de prueba (datos FICTICIOS, deterministas). Uso: python3 tests/fixtures/generate_fixtures.py
Los 5 de la peticion + el 6 (columna duplicada) que anade la fabrica porque la HU exige esa validacion."""
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from xlsx_writer import build_xlsx  # noqa: E402

COLS = ["Segmento", "Línea", "Rango_plazo_inferior", "Rango_monto_inferior", "OPEX_EA"]


def valid_rows():
    """36 registros (3 segmentos x 2 lineas x 3 plazos x 2 montos) en orden mezclado, para probar orden y 4 paginas."""
    rows = [[s, l, p, m, round(1.5 + 0.25 * i, 2)]
            for i, (s, l, p, m) in enumerate((s, l, p, m)
                                             for s in ("SEG_FICTICIO_A", "SEG_FICTICIO_B", "SEG_FICTICIO_C")
                                             for l in ("LINEA_FICTICIA_1", "LINEA_FICTICIA_2")
                                             for p in (60, 120, 180) for m in (0, 50000000))]
    random.Random(18).shuffle(rows)
    return rows


def files():
    v = valid_rows()
    dup = [r[:] for r in v[:6]] + [v[0][:4] + [9.9]]            # llave repetida de la primera fila (fila 8 del Excel)
    return {
        "opex_vivienda_valido.xlsx": [COLS] + v,
        "opex_vivienda_duplicados.xlsx": [COLS] + dup,
        "opex_vivienda_columna_faltante.xlsx": [COLS[:4]] + [r[:4] for r in v[:5]],
        "opex_vivienda_columna_adicional.xlsx": [COLS + ["Comentario"]] + [r + ["texto ignorado"] for r in v[:5]],
        "opex_vivienda_fuera_de_rango.xlsx": [COLS] + [v[0][:4] + [101], v[1][:3] + [-5, 2.0], v[2][:4] + ["abc"], v[3][:4] + ["12.5%"]],
        "opex_vivienda_columna_duplicada.xlsx": [COLS + ["OPEX_EA"]] + [r + [1] for r in v[:5]],
    }


if __name__ == "__main__":
    for name, rows in files().items():
        with open(os.path.join(HERE, name), "wb") as fh:
            fh.write(build_xlsx(rows))
        print("generado", name, len(rows) - 1, "filas de datos")
