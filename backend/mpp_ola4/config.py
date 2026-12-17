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
    # TO_116 - S116-2: columnas y ORDEN de CONFIG_JSON_COMMERCIAL_PLANT (no se cambia el orden de columnas)
    "commercial_plant": {
        "name": "Planta comercial personas",
        "view": "ADMMPP.VW_PLANTA_COMERCIAL",  # sandbox; real: SP_GET_PLANTA_COMERCIAL
        "valid_columns": ["CÓDIGO DEL COMERCIAL", "USUARIO COMERCIAL ORIGINADOR", "ZONA COMERCIAL"],
        "fields": ["codigo", "usuario_comercial_originador", "zona_comercial"],
        "sort_fields": ["zona_comercial"],  # criterio 2: Zona comercial ascendente (estable: empates en orden de cargue)
        "filter_fields": [],               # la HU no pide filtros
        "catalogs": {},
    },
}


# TO_117 - criterio 1: los 5 parametros de valor unico. serviceType -> (nombre visible, productos). S117-1: LI y Vivienda;
# Valor PI maxima y Spread tasa minima existen para los dos (molde); los otros tres solo para Libre Inversion en el molde.
PRODUCT_LI, PRODUCT_VIV = "Libre Inversión", "Vivienda"
HISTORY_PARAMS = {
    "penalty_cred_acc": "Castigo abono a cuenta",
    "usury_rate": "Tasa de usura",
    "currentDeposists_percentageAv": "Porcentaje disponibilidad depósitos actuales",
    "pi_max_value": "Valor PI máxima",
    "min_rate_padlock": "Spread tasa mínima modelo",
}
HISTORY_PARAMS_PRODUCTS = {
    "penalty_cred_acc": [PRODUCT_LI], "usury_rate": [PRODUCT_LI], "currentDeposists_percentageAv": [PRODUCT_LI],
    "pi_max_value": [PRODUCT_LI, PRODUCT_VIV], "min_rate_padlock": [PRODUCT_LI, PRODUCT_VIV],
}
HISTORY_COLUMNS = ["Producto", "Usuario que hizo el cargue", "Fecha de cargue", "Valor cargado"]
NO_DATA_MESSAGE = "Sin información para el rango seleccionado"  # S117-4


def env(name, default=None):
    return os.environ.get(name, default)


def max_errors():
    return int(env("MAX_ERRORS_REPORTED", "100"))
