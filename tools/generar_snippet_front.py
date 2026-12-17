"""Genera el snippet de la entrada `ParameterDefinition` (Angular, NO compilado) de cada parametro de la Ola 2 desde
backend/mpp_opex/specs.py, para que columnas, excelColumns y orden coincidan con el backend. Salida: front/*.snippet.ts.
Uso: python3 tools/generar_snippet_front.py"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "backend"))
from mpp_opex import config  # noqa: E402
from mpp_opex.specs import SPECS  # noqa: E402

PILOT = ("opex_vivienda",)
# Catalogos del front que el molde SI nombra (segments_catalog, clusters_catalog, cluster_range_catalog, products_catalog,
# destinations_catalog, type_credit_catalog). Los demas no se inventan: quedan NO_DEFINIDO.
FRONT_CATALOGS = {"segmentos": "segments_catalog", "destinos": "destinations_catalog", "clusters": "clusters_catalog",
                  "rangos_cluster": "cluster_range_catalog", "productos": "products_catalog"}
CONST = lambda spec: spec.param_type.upper() + "_DEFINITION"  # noqa: E731


def snippet(spec):
    cols = config.valid_columns(spec)
    ed = bool(spec.editable)
    lines = ["/**",
             " * FRONT REAL (Angular) - SNIPPET, NO COMPILADO. GENERADO por tools/generar_snippet_front.py desde backend/mpp_opex/specs.py.",
             " * %s %s. El archivo real `parameter-definitions.config.ts` NO esta en este repositorio ni en Kora (solo el molde descrito en"
             % (spec.hu, spec.title),
             " * Kora > par_metros_pricing_personas_historias_de > molde_parametro_pricing). Esta entrada sigue esa forma; los tipos, imports y",
             " * catalogos marcados NO_DEFINIDO deben confirmarse contra el codigo real. Pegar el objeto en el arreglo del archivo real.",
             " */",
             "// import { ParameterDefinition } from '...';   // NO_DEFINIDO: ruta real del tipo",
             "",
             "export const %s /* : ParameterDefinition */ = {" % CONST(spec),
             "  name: '%s'," % spec.title,
             "  serviceType: '%s',   // NO_DEFINIDO D7: nombre del tipo; viaja al backend como ?paramType=" % spec.param_type,
             "  viewType: 'table',",
             "  products: ['VIVIENDA'],   // real: [Product.VIVIENDA] (2)",
             "  supportsFileUpload: true, // cargue masivo Excel",
             ("  editButton: true,         // CA6/S014-2: edicion manual de registros existentes; sin deleteButton (no se eliminan a mano)"
              if ed else "  readOnly: true,           // solo consulta; el Excel es la unica via de actualizacion"),
             "  percentage: true,         // NO_DEFINIDO: confirmar el efecto real de esta bandera sobre las columnas porcentaje",
             "  columns: [                // NO_DEFINIDO: forma exacta de ParameterTableColumn"]
    for c in spec.columns:
        lines.append("    { key: '%s', label: '%s' }," % (c.field, c.title))
    lines.append("  ],")
    lines.append("  excelColumns: [%s], // = VALID_COLUMNS del backend" % ", ".join("'%s'" % c for c in cols))
    lines.append("  sortFields: [             # orden ascendente de la HU; texto alfabetico, numericos por valor".replace("#", "//"))
    for f in spec.sort:
        lines.append("    { key: '%s', direction: 'asc' }," % f)
    lines.append("  ],")
    cats = []
    for c in spec.columns:
        if c.kind == "catalog":
            cats.append("    '%s',%s" % (FRONT_CATALOGS[c.catalog], "   // %s" % c.field) if c.catalog in FRONT_CATALOGS
                        else "    // NO_DEFINIDO: catalogo del front para %s (%s); no se inventan nombres" % (c.field, c.catalog))
    lines += ["  catalogs: ["] + cats + ["  ],", "};", ""]
    return "\n".join(lines)


def main():
    for spec in SPECS.values():
        if spec.param_type in PILOT:
            continue
        name = "parameter-definitions.%s.snippet.ts" % spec.param_type.replace("_", "-")
        with open(os.path.join(ROOT, "front", name), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(snippet(spec))
        print("escrito front/" + name)


if __name__ == "__main__":
    main()
