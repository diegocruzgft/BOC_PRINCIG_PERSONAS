"""Configuracion declarativa por tipo de parametro (patron CONFIG_JSON_<TIPO> + VIEWS_BY_PARAM_TYPE del molde).
`fields` = nombre interno de cada columna de VALID_COLUMNS, en el mismo orden."""
import os

DUP_MESSAGE = "El registro que intenta cargar ya existe para la llave {key}"  # S0 (pendiente de validacion del negocio)
PAGE_SIZE = 10

PARAMS = {
    # TO_114 - S114-2: columnas de CONFIG_JSON_SPECIAL_SEGMENTS. Nombre visible renombrado (criterio 1).
    "special_segments": {
        "name": "Tasas segmentos especiales",
        "view": "ADMMPP.VW_TASAS_SEG_ESPECIALES",  # sandbox; real: VW_DETALLES_SEGMENTOS_ESPEC
        "valid_columns": ["SEGMENTO ESPECIAL", "SEGMENTO", "DESTINO", "SEGURO CUOTA PROTEGIDA", "SEGURO VIVE LA VIDA",
                          "TASA ESPECIAL MV", "FECHA VIGENCIA", "ESTADO"],
        "fields": ["segmento_especial", "segmento", "destino", "seguro_cuota_protegida", "seguro_vive_la_vida",
                   "tasa_especial_mv", "fecha_vigencia", "estado"],
        # criterio 4: orden y filtro por estos 5 campos, ascendente
        "sort_fields": ["segmento_especial", "segmento", "destino", "seguro_cuota_protegida", "seguro_vive_la_vida"],
        "filter_fields": ["segmento_especial", "segmento", "destino", "seguro_cuota_protegida", "seguro_vive_la_vida"],
        "catalogs": {"segmento_especial": "special_segments_admin", "segmento": "segments_catalog",
                     "destino": "destinations_catalog"},
    },
}


def env(name, default=None):
    return os.environ.get(name, default)


def max_errors():
    return int(env("MAX_ERRORS_REPORTED", "100"))
