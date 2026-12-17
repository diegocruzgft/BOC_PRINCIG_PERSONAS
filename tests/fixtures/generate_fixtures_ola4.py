"""Genera los Excel ficticios de la Ola 4 (deterministas). Uso: python3 tests/fixtures/generate_fixtures_ola4.py
Se amplia HU por HU: TO_114 (tasas_segmentos_especiales_*), TO_116 (planta_comercial_*)."""
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from xlsx_writer import build_xlsx  # noqa: E402

SSE_COLS = ["SEGMENTO ESPECIAL", "SEGMENTO", "DESTINO", "SEGURO CUOTA PROTEGIDA", "SEGURO VIVE LA VIDA",
            "TASA ESPECIAL MV", "FECHA VIGENCIA", "ESTADO"]


def sse_valid_rows():
    """24 registros (2 x 3 x 2 x 2) mezclados: 3 paginas de 10 (10, 10, 4)."""
    rows = [[se, sg, d, cp, vv, round(0.85 + 0.01 * i, 2), "2026-12-01", "ACTIVO"]
            for i, (se, sg, d, cp, vv) in enumerate((se, sg, d, cp, vv)
                for se in ("SEG_ESPECIAL_FICTICIO_1", "SEG_ESPECIAL_FICTICIO_2")
                for sg in ("SEG_FICTICIO_A", "SEG_FICTICIO_B", "SEG_FICTICIO_C")
                for d in ("DESTINO_FICTICIO_1", "DESTINO_FICTICIO_2")
                for cp, vv in (("SI", "SI"), ("NO", "NO")))]
    random.Random(114).shuffle(rows)
    return rows


def files():
    v = sse_valid_rows()
    out = {
        "tasas_segmentos_especiales_valido.xlsx": [SSE_COLS] + v,
        "tasas_segmentos_especiales_segundo_cargue.xlsx": [SSE_COLS] + v[:3],
        "tasas_segmentos_especiales_fuera_de_catalogo.xlsx": [SSE_COLS, v[0][:], ["NO_EXISTE", v[1][1], v[1][2]] + v[1][3:],
                                                              v[2][:1] + ["SEG_NO_EXISTE"] + v[2][2:], v[3][:2] + ["DESTINO_NO_EXISTE"] + v[3][3:]],
        "tasas_segmentos_especiales_columna_faltante.xlsx": [SSE_COLS[:7]] + [r[:7] for r in v[:3]],
    }
    out.update(extra_files())
    return out


PC_COLS = ["CÓDIGO DEL COMERCIAL", "USUARIO COMERCIAL ORIGINADOR", "ZONA COMERCIAL"]


def pc_rows():
    zonas = ["ZONA_NORTE", "ZONA_CENTRO", "ZONA_SUR", "ZONA_ORIENTE"]
    rows = [["COM%03d" % i, "usuario.ficticio%d" % i, zonas[i % 4]] for i in range(1, 13)]
    random.Random(116).shuffle(rows)
    return rows


def extra_files():
    r = pc_rows()
    return {
        "planta_comercial_valida.xlsx": [PC_COLS] + r,
        # el mismo codigo repetido en las filas 3 y 6 (exacto) y otro repetido con distinta escritura (filas 4 y 7)
        "planta_comercial_duplicados.xlsx": [PC_COLS, r[0], r[1], [r[0][0], "otro.usuario", "ZONA_SUR"], r[2], r[3],
                                             [r[1][0].lower() + " ", "otro.usuario", "ZONA_NORTE"]],
        "planta_comercial_columna_faltante.xlsx": [PC_COLS[:2]] + [x[:2] for x in r[:4]],
    }


if __name__ == "__main__":
    for name, rows in files().items():
        with open(os.path.join(HERE, name), "wb") as fh:
            fh.write(build_xlsx(rows))
        print("generado", name, len(rows) - 1, "filas de datos")
