"""Genera los Excel de prueba de HU-VIV_020 RP Actual (datos FICTICIOS, deterministas).
Uso: python3 tests/fixtures/generate_fixtures_rp_actual.py"""
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from xlsx_writer import build_xlsx  # noqa: E402

COLS = ["Segmento", "Línea", "Rango_inferior_RP_actual", "Clúster", "Rango_cluster", "Piso_RP_actual", "Techo_RP_actual",
        "Parametro_ponderacion_portafolio_actual", "Parametro_ponderacion_portafolio_nuevo"]
SEGS = ("SEG_FICTICIO_A", "SEG_FICTICIO_B", "SEG_FICTICIO_C")
LINS = ("LINEA_FICTICIA_1", "LINEA_FICTICIA_2")


def valid_rows():
    """36 registros: 2 clusters x 2 rangos de cluster x 9 rangos inferiores distintos (escala valida), en orden mezclado."""
    rows = []
    for c in ("CLUSTER_FICTICIO_1", "CLUSTER_FICTICIO_2"):
        for rc in ("RANGO_CLUSTER_FICTICIO_A", "RANGO_CLUSTER_FICTICIO_B"):
            for i in range(9):
                rows.append([SEGS[i % 3], LINS[i % 2], -20 + 5 * i, c, rc, -10, 10 + i, 60 + i, 40 - i])
    random.Random(20).shuffle(rows)
    return rows


def files():
    v = valid_rows()
    g = v[0]  # una fila base
    dup = [r[:] for r in v[:4]] + [v[0][:5] + [-1, 5, 70, 30]]                    # misma llave de 5 campos que la primera fila (rechazo en la fila 6)
    # escala: mismo Clúster y Rango_cluster, mismo Rango_inferior en filas no contiguas y con otro segmento (la llave NO se repite)
    esc = [["SEG_FICTICIO_A", "LINEA_FICTICIA_1", 10, "CLUSTER_FICTICIO_1", "RANGO_CLUSTER_FICTICIO_A", -5, 5, 50, 50],
           ["SEG_FICTICIO_A", "LINEA_FICTICIA_1", 30, "CLUSTER_FICTICIO_1", "RANGO_CLUSTER_FICTICIO_A", -5, 5, 50, 50],
           ["SEG_FICTICIO_B", "LINEA_FICTICIA_2", 10, "CLUSTER_FICTICIO_1", "RANGO_CLUSTER_FICTICIO_A", -5, 5, 50, 50],
           ["SEG_FICTICIO_A", "LINEA_FICTICIA_1", 10, "CLUSTER_FICTICIO_2", "RANGO_CLUSTER_FICTICIO_A", -5, 5, 50, 50]]  # otro clúster: valido
    pond = [r[:] for r in v[:4]]
    pond[0][7:9] = [60, 30]                  # suma 90: rechazada (fila 2)
    pond[1][7:9] = [60, 40.0001]             # suma 100.0001: dentro de la tolerancia (valida)
    pond[2][7:9] = [60, 40.0002]             # suma 100.0002: fuera de tolerancia (fila 4)
    rango = [g[:2] + [-10000000000] + g[3:], g[:2] + [100.0001] + g[3:], g[:2] + [-9999999999] + g[3:],
             g[:2] + [1.23456] + g[3:5] + [-5, 5, 50, 50], g[:2] + [1] + g[3:7] + [101, -1], g[:2] + [2] + g[3:5] + [-101, 5, 50, 50], g[:2] + [3] + g[3:5] + [-5, -1, 50, 50]]
    return {
        "rp_actual_valido.xlsx": [COLS] + v,
        "rp_actual_duplicados.xlsx": [COLS] + dup,
        "rp_actual_columna_faltante.xlsx": [COLS[:8]] + [r[:8] for r in v[:5]],
        "rp_actual_columna_adicional.xlsx": [COLS + ["Comentario"]] + [r + ["texto ignorado"] for r in v[:5]],
        "rp_actual_columna_duplicada.xlsx": [COLS + ["Techo_RP_actual"]] + [r + [1] for r in v[:5]],
        "rp_actual_escala_repetida.xlsx": [COLS] + esc,
        "rp_actual_ponderacion.xlsx": [COLS] + pond,
        "rp_actual_fuera_de_rango.xlsx": [COLS] + rango,
    }


if __name__ == "__main__":
    for name, rows in files().items():
        with open(os.path.join(HERE, name), "wb") as fh:
            fh.write(build_xlsx(rows))
        print("generado", name, len(rows) - 1, "filas de datos")
