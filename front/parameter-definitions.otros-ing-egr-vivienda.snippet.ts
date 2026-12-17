/**
 * FRONT REAL (Angular) - SNIPPET, NO COMPILADO. GENERADO por tools/generar_snippet_front.py desde backend/mpp_opex/specs.py.
 * VIV_019 Otros ingresos y egresos Vivienda. El archivo real `parameter-definitions.config.ts` NO esta en este repositorio ni en Kora (solo el molde descrito en
 * Kora > par_metros_pricing_personas_historias_de > molde_parametro_pricing). Esta entrada sigue esa forma; los tipos, imports y
 * catalogos marcados NO_DEFINIDO deben confirmarse contra el codigo real. Pegar el objeto en el arreglo del archivo real.
 */
// import { ParameterDefinition } from '...';   // NO_DEFINIDO: ruta real del tipo

export const OTROS_ING_EGR_VIVIENDA_DEFINITION /* : ParameterDefinition */ = {
  name: 'Otros ingresos y egresos Vivienda',
  serviceType: 'otros_ing_egr_vivienda',   // NO_DEFINIDO D7: nombre del tipo; viaja al backend como ?paramType=
  viewType: 'table',
  products: ['VIVIENDA'],   // real: [Product.VIVIENDA] (2)
  supportsFileUpload: true, // cargue masivo Excel
  readOnly: true,           // solo consulta; el Excel es la unica via de actualizacion
  percentage: true,         // NO_DEFINIDO: confirmar el efecto real de esta bandera sobre las columnas porcentaje
  columns: [                // NO_DEFINIDO: forma exacta de ParameterTableColumn
    { key: 'segmento', label: 'Segmento' },
    { key: 'linea', label: 'Línea' },
    { key: 'rango_plazo_inferior', label: 'Rango plazo inferior' },
    { key: 'rango_monto_inferior', label: 'Rango monto inferior' },
    { key: 'otros_ingresos_egresos_ea', label: 'Otros ingresos y egresos EA' },
  ],
  excelColumns: ['Segmento', 'Línea', 'Rango_plazo_inferior', 'Rango_monto_inferior', 'Otros_ingresos_y_egresos_EA'], // = VALID_COLUMNS del backend
  sortFields: [             // orden ascendente de la HU; texto alfabetico, numericos por valor
    { key: 'segmento', direction: 'asc' },
    { key: 'linea', direction: 'asc' },
    { key: 'rango_plazo_inferior', direction: 'asc' },
    { key: 'rango_monto_inferior', direction: 'asc' },
  ],
  catalogs: [
    'segments_catalog',   // segmento
    // NO_DEFINIDO: catalogo del front para linea (lineas); no se inventan nombres
  ],
};
