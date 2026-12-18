/**
 * FRONT REAL (Angular) - SNIPPET, NO COMPILADO. HU-VIV_020 RP Actual Vivienda.
 * Archivo real: shared/components/parameters/personal/config/parameter-definitions.config.ts (NO esta en este repositorio).
 * Misma forma de ParameterDefinition del molde y del snippet de OPEX Vivienda; pegar el objeto dentro del arreglo real.
 * Los nombres marcados NO_DEFINIDO deben confirmarse contra el codigo real.
 */
export const RP_ACTUAL_VIVIENDA_DEFINITION /* : ParameterDefinition */ = {
  name: 'RP Actual Vivienda',
  serviceType: 'rp_actual_vivienda',       // NO_DEFINIDO: nombre del tipo; viaja como ?paramType=. En LI el equivalente es 'cwp'
  viewType: 'table',
  products: ['VIVIENDA'],                  // real: [Product.VIVIENDA] (2)
  supportsFileUpload: true,                // S020-1: actualizacion solo por Excel
  readOnly: true,                          // S020-1 / CA6: sin edicion manual (ni editButton ni deleteButton)
  percentage: true,                        // NO_DEFINIDO: confirmar el efecto real de la bandera sobre las 5 columnas porcentuales
  columns: [
    { key: 'segmento', label: 'Segmento' },
    { key: 'linea', label: 'Línea' },
    { key: 'rango_inferior', label: 'Rango inferior RP actual (%)' },
    { key: 'cluster', label: 'Clúster' },
    { key: 'rango_cluster', label: 'Rango clúster' },
    { key: 'piso', label: 'Piso RP actual (%)' },
    { key: 'techo', label: 'Techo RP actual (%)' },
    { key: 'pond_actual', label: 'Ponderación portafolio actual (%)' },
    { key: 'pond_nuevo', label: 'Ponderación portafolio nuevo (%)' },
  ],
  excelColumns: ['Segmento', 'Línea', 'Rango_inferior_RP_actual', 'Clúster', 'Rango_cluster', 'Piso_RP_actual', 'Techo_RP_actual',
                 'Parametro_ponderacion_portafolio_actual', 'Parametro_ponderacion_portafolio_nuevo'], // = VALID_COLUMNS del backend
  sortFields: [                            // CA4
    { key: 'segmento', direction: 'asc' },
    { key: 'linea', direction: 'asc' },
    { key: 'rango_inferior', direction: 'asc' },   // numerico
  ],
  filterFields: ['segmento', 'linea', 'cluster', 'rango_cluster'],  // CA3; NO_DEFINIDO: nombre real de la propiedad de filtros
  catalogs: [
    'segments_catalog',                    // existe segun el molde (TO_094)
    'clusters_catalog',                    // existe segun el molde (TO_098)
    'cluster_range_catalog',               // existe segun el molde (TO_099)
    // NO_DEFINIDO: catalogo de lineas (VIV_002); el molde no dice cual es. No se inventa.
  ],
};
// Si el cargue de Excel del front real valida columnas con excelColumns, la validacion de escala (S020-2) y de ponderacion
// (S020-3) NO se hace en el front: la hace el backend (LoadCurrentWeightedProfitabilityHomeLoanParamsUseCase, check_business_rules).
// Rangos, catalogos y duplicados (mensaje S0 v2 "El registro que intenta cargar ya existe para la llave ...") los valida el SP y el
// front solo muestra el mensaje que devuelve la API (sin textos fijos).
