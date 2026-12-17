/**
 * FRONT REAL (Angular) - SNIPPET, NO COMPILADO. GENERADO por tools/generar_snippet_front.py desde backend/mpp_opex/specs.py.
 * VIV_021 RO Vivienda. El archivo real `parameter-definitions.config.ts` NO esta en este repositorio ni en Kora (solo el molde descrito en
 * Kora > par_metros_pricing_personas_historias_de > molde_parametro_pricing). Esta entrada sigue esa forma; los tipos, imports y
 * catalogos marcados NO_DEFINIDO deben confirmarse contra el codigo real. Pegar el objeto en el arreglo del archivo real.
 */
// import { ParameterDefinition } from '...';   // NO_DEFINIDO: ruta real del tipo

export const RO_VIVIENDA_DEFINITION /* : ParameterDefinition */ = {
  name: 'RO Vivienda',
  serviceType: 'ro_vivienda',   // NO_DEFINIDO D7: nombre del tipo; viaja al backend como ?paramType=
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
    { key: 'rango_score_inferior', label: 'Rango score inferior' },
    { key: 'rango_monto_inferior', label: 'Rango monto inferior' },
    { key: 'rango_plazo_inferior', label: 'Rango plazo inferior' },
    { key: 'cluster', label: 'Clúster' },
    { key: 'rango_cluster', label: 'Rango clúster' },
    { key: 'rentabilidad_objetivo', label: 'Rentabilidad objetivo' },
    { key: 'cumplimiento_ro', label: 'Cumplimiento RO' },
  ],
  excelColumns: ['Segmento', 'Línea', 'Destino', 'Tipo tasa', 'Rango_score_inferior', 'Rango_monto_inferior', 'Rango_plazo_inferior', 'Clúster', 'Rango_cluster', 'Rentabilidad_objetivo', 'Cumplimiento_RO'], // = VALID_COLUMNS del backend
  sortFields: [             // orden ascendente de la HU; texto alfabetico, numericos por valor
    { key: 'segmento', direction: 'asc' },
    { key: 'linea', direction: 'asc' },
    { key: 'destino', direction: 'asc' },
    { key: 'tipo_tasa', direction: 'asc' },
    { key: 'rango_score_inferior', direction: 'asc' },
    { key: 'rango_monto_inferior', direction: 'asc' },
    { key: 'rango_plazo_inferior', direction: 'asc' },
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
