/**
 * FRONT REAL (Angular) - SNIPPET, NO COMPILADO. GENERADO por tools/generar_snippet_front.py desde backend/mpp_opex/specs.py.
 * VIV_022 Cumplimiento RO Vivienda (Ajuste). El archivo real `parameter-definitions.config.ts` NO esta en este repositorio ni en Kora (solo el molde descrito en
 * Kora > par_metros_pricing_personas_historias_de > molde_parametro_pricing). Esta entrada sigue esa forma; los tipos, imports y
 * catalogos marcados NO_DEFINIDO deben confirmarse contra el codigo real. Pegar el objeto en el arreglo del archivo real.
 */
// import { ParameterDefinition } from '...';   // NO_DEFINIDO: ruta real del tipo

export const CUMPLIMIENTO_RO_VIVIENDA_DEFINITION /* : ParameterDefinition */ = {
  name: 'Cumplimiento RO Vivienda (Ajuste)',
  serviceType: 'cumplimiento_ro_vivienda',   // NO_DEFINIDO D7: nombre del tipo; viaja al backend como ?paramType=
  viewType: 'table',
  products: ['VIVIENDA'],   // real: [Product.VIVIENDA] (2)
  supportsFileUpload: true, // cargue masivo Excel
  readOnly: true,           // solo consulta; el Excel es la unica via de actualizacion
  percentage: true,         // NO_DEFINIDO: confirmar el efecto real de esta bandera sobre las columnas porcentaje
  columns: [                // NO_DEFINIDO: forma exacta de ParameterTableColumn
    { key: 'segmento', label: 'Segmento' },
    { key: 'linea', label: 'Línea' },
    { key: 'destino', label: 'Destino' },
    { key: 'tipo_tasa', label: 'Tipo tasa' },
    { key: 'cluster', label: 'Clúster' },
    { key: 'rango_cluster', label: 'Rango clúster' },
    { key: 'ajuste_cumplimiento_ro', label: 'Ajuste Cumplimiento RO' },
  ],
  excelColumns: ['Segmento', 'Línea', 'Destino', 'Tipo tasa', 'Cluster', 'Rango_cluster', 'Ajuste_Cumplimiento_RO'], // = VALID_COLUMNS del backend
  sortFields: [             // orden ascendente de la HU; texto alfabetico, numericos por valor
    { key: 'segmento', direction: 'asc' },
    { key: 'linea', direction: 'asc' },
    { key: 'destino', direction: 'asc' },
    { key: 'tipo_tasa', direction: 'asc' },
    { key: 'cluster', direction: 'asc' },
    { key: 'rango_cluster', direction: 'asc' },
  ],
  catalogs: [
    'segments_catalog',   // segmento
    // NO_DEFINIDO: catalogo del front para linea (lineas); no se inventan nombres
    'destinations_catalog',   // destino
    // NO_DEFINIDO: catalogo del front para tipo_tasa (tipos_tasa); no se inventan nombres
    'clusters_catalog',   // cluster
    'cluster_range_catalog',   // rango_cluster
  ],
};
