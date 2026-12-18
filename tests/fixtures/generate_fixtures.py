"""Genera los 6 Excel de prueba (datos FICTICIOS, deterministas). Uso: python3 tests/fixtures/generate_fixtures.py
Los 5 de la peticion + el 6 (columna duplicada) que anade la fabrica porque la HU exige esa validacion."""
import itertools
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "backend"))
from xlsx_writer import build_xlsx  # noqa: E402
import config  # noqa: E402
from api.home_loan_params_controller import LOAD_USE_CASES  # noqa: E402
from infrastructure.repositories.in_memory_home_loan_param_repository import SEED_PLAZOS  # noqa: E402

COLS = ["Segmento", "Línea", "Rango_plazo_inferior", "Rango_monto_inferior", "OPEX_EA"]


def valid_rows():
    """36 registros (3 segmentos x 2 lineas x 3 plazos x 2 montos) en orden mezclado, para probar orden y 4 paginas."""
    rows = [[s, l, p, m, "%s%%" % round(1.5 + 0.25 * i, 2)]   # OPEX_EA como puntos con % ("1.5%"): el parse_percent de esta rama toma el numero sin % como fraccion
            for i, (s, l, p, m) in enumerate((s, l, p, m)
                                             for s in ("SEG_FICTICIO_A", "SEG_FICTICIO_B", "SEG_FICTICIO_C")
                                             for l in ("LINEA_FICTICIA_1", "LINEA_FICTICIA_2")
                                             for p in (60, 120, 180) for m in (0, 50000000))]
    random.Random(18).shuffle(rows)
    return rows


def files():
    v = valid_rows()
    dup = [r[:] for r in v[:6]] + [v[0][:4] + ["9.9%"]]            # llave repetida de la primera fila (fila 8 del Excel)
    return {
        "opex_vivienda_valido.xlsx": [COLS] + v,
        "opex_vivienda_duplicados.xlsx": [COLS] + dup,
        "opex_vivienda_columna_faltante.xlsx": [COLS[:4]] + [r[:4] for r in v[:5]],
        "opex_vivienda_columna_adicional.xlsx": [COLS + ["Comentario"]] + [r + ["texto ignorado"] for r in v[:5]],
        "opex_vivienda_fuera_de_rango.xlsx": [COLS] + [v[0][:4] + ["101%"], v[1][:3] + [-5, "2%"], v[2][:4] + ["abc"], v[3][:4] + ["12.5%"]],
        "opex_vivienda_columna_duplicada.xlsx": [COLS + ["OPEX_EA"]] + [r + ["1%"] for r in v[:5]],
    }


# ---------------------------------------------------------------- Ola 2 (SF-216): un juego de 6 Excel por parametro ----
# Valores de las columnas llave de cada parametro (datos FICTICIOS que existen en los catalogos del sandbox). El conjunto
# valido es una muestra determinista (semilla fija) del producto cartesiano, hasta MAX_ROWS filas, en orden mezclado.
MAX_ROWS = 36
SEGS = ["SEG_FICTICIO_A", "SEG_FICTICIO_B", "SEG_FICTICIO_C"]
LINS = ["LINEA_FICTICIA_1", "LINEA_FICTICIA_2"]
FX = {
    "cumplimiento_ro_vivienda": dict(seed=22, keys=dict(
        segmento=SEGS, linea=LINS, destino=["DESTINO_FICTICIO_1", "DESTINO_FICTICIO_2"],
        tipo_tasa=["TASA_FICTICIA_FIJA", "TASA_FICTICIA_VARIABLE"], cluster=["CLUSTER_FICTICIO_A", "CLUSTER_FICTICIO_B"],
        rango_cluster=["RANGO_FICTICIO_1", "RANGO_FICTICIO_2"])),
    # S016-1: llave de 6 campos. Subrogacion mezcla el booleano de Excel (True) y el texto "No" para probar ambas formas.
    "cor_pi_vivienda": dict(seed=16, keys=dict(
        segmento=SEGS, linea=LINS, rango_monto_inferior=[0, 50000000], rango_pi_inferior=[0.0, 0.05, 0.1],
        subrogacion=[True, "No"], estado_garantia=["Nuevo", "Usada"]),
        values=lambda i, attrs: {"cor_pi_ea": round(0.01 + 0.0025 * (i % 30), 4)}),
    # S015-1: llave de 7 campos (CA2). Subrogacion mezcla el booleano de Excel y el texto "No".
    "cor_score_vivienda": dict(seed=15, keys=dict(
        segmento=SEGS, linea=LINS, rango_plazo_inferior=[12, 60], rango_monto_inferior=[0, 50000000], rango_score_inferior=[0, 500],
        subrogacion=[True, "No"], estado_garantia=["Nuevo", "Usada"]),
        values=lambda i, attrs: {"cor_score_ea": round(0.02 + 0.0025 * (i % 30), 4)}),
    # S019-1 / S019-2: reemplazo total; duplicados solo dentro del archivo. Plazos del catalogo de VIVIENDA.
    "otros_ing_egr_vivienda": dict(seed=19, keys=dict(
        segmento=SEGS, linea=LINS, rango_plazo_inferior=[60, 120, 180], rango_monto_inferior=[0, 50000000])),
    # S021-3: llave de 9 campos (CA2), sin validar coherencia de rangos.
    "ro_vivienda": dict(seed=21, keys=dict(
        segmento=SEGS, linea=LINS, destino=["DESTINO_FICTICIO_1", "DESTINO_FICTICIO_2"], tipo_tasa=["TASA_FICTICIA_FIJA", "TASA_FICTICIA_VARIABLE"],
        rango_score_inferior=[0, 500], rango_monto_inferior=[0, 50000000], rango_plazo_inferior=[60, 120],
        cluster=["CLUSTER_FICTICIO_A", "CLUSTER_FICTICIO_B"], rango_cluster=["RANGO_FICTICIO_1", "RANGO_FICTICIO_2"]),
        values=lambda i, attrs: {"rentabilidad_objetivo": round(0.05 + 0.0025 * (i % 20), 4), "cumplimiento_ro": round((i % 30 - 15) * 0.01, 4)}),
    # S014-1: llave Producto - Tipo Tasa - Plazo. Solo pares (producto, plazo) que existen en PRODUCTO_PLAZOS del sandbox.
    "factor_ajuste_ftp_vivienda": dict(seed=14, combos=lambda: [
        (prod, tipo, plazo) for prod, plazos in SEED_PLAZOS.items() for plazo in plazos
        for tipo in ("TASA_FICTICIA_FIJA", "TASA_FICTICIA_VARIABLE")]),
}


def ola2_rows(pt):
    load, fx = LOAD_USE_CASES[pt], FX[pt]
    key_attrs = load.key_attrs()
    value_attrs = [c.attr for c in load.COLUMNS if not c.key]
    combos = fx["combos"]() if "combos" in fx else list(itertools.product(*[fx["keys"][f] for f in key_attrs]))
    rnd = random.Random(fx["seed"])
    if len(combos) > MAX_ROWS:
        combos = rnd.sample(combos, MAX_ROWS)
    rnd.shuffle(combos)
    rows = []
    for i, combo in enumerate(combos):
        rec = dict(zip(key_attrs, combo))
        rec.update(fx.get("values", lambda i, attrs: {f: round((i % 40 - 20) * 0.005, 4) for f in attrs})(i, value_attrs))
        rows.append([rec[c.attr] for c in load.COLUMNS])
    return rows


def ola2_files(pt):
    load = LOAD_USE_CASES[pt]
    cols, v = config.valid_columns(pt, [c.header for c in load.COLUMNS]), ola2_rows(pt)
    vi = next(i for i, c in enumerate(load.COLUMNS) if not c.key)            # primera columna de valor
    ii = next((i for i, c in enumerate(load.COLUMNS) if c.kind == "int"), None)

    def put(row, i, val):
        r = row[:]
        r[i] = val
        return r
    dup = [r[:] for r in v[:6]] + [put(v[0], vi, 0.01)]   # llave repetida de la primera fila (fila 8)
    bad = [put(v[0], vi, 5), put(v[1], ii if ii is not None else vi, -5), put(v[2], vi, "abc"), put(v[3], vi, "12.5%")]
    return {
        "%s_valido.xlsx" % pt: [cols] + v,
        "%s_duplicados.xlsx" % pt: [cols] + dup,
        "%s_columna_faltante.xlsx" % pt: [cols[:-1]] + [r[:-1] for r in v[:5]],
        "%s_columna_adicional.xlsx" % pt: [cols + ["Comentario"]] + [r + ["texto ignorado"] for r in v[:5]],
        "%s_fuera_de_rango.xlsx" % pt: [cols] + bad,
        "%s_columna_duplicada.xlsx" % pt: [cols + [cols[-1]]] + [r + ["1%"] for r in v[:5]],
    }


def all_files():
    out = dict(files())
    for pt in FX:
        if pt in LOAD_USE_CASES:  # solo los parametros ya registrados en el controlador
            out.update(ola2_files(pt))
    return out


if __name__ == "__main__":
    for name, rows in all_files().items():
        with open(os.path.join(HERE, name), "wb") as fh:
            fh.write(build_xlsx(rows))
        print("generado", name, len(rows) - 1, "filas de datos")
