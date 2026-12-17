/**
 * FRONT REAL (Angular) - SNIPPET, NO COMPILADO.
 * El archivo real `parameter-definitions.config.ts` NO esta en este repositorio ni en Kora (solo el molde descrito en
 * Kora > par_metros_pricing_personas_historias_de > molde_parametro_pricing). Esta entrada sigue la forma de
 * `ParameterDefinition` descrita en el molde; los tipos, nombres de import y de catalogos marcados NO_DEFINIDO deben
 * confirmarse contra el codigo real. Pegar el objeto dentro del arreglo del archivo real.
 * La pantalla del sandbox (front/sandbox/, HTML+JS sin build) es otra cosa: NO es codigo del modulo financiero.
 */
// import { ParameterDefinition } from '...';   // NO_DEFINIDO: ruta real del tipo
// import { Product } from '...';               // NO_DEFINIDO: enum con VIVIENDA(2) segun el molde

export const OPEX_VIVIENDA_DEFINITION /* : ParameterDefinition */ = {
  name: 'OPEX Vivienda',
  serviceType: 'opex_vivienda',            // NO_DEFINIDO D7: nombre del tipo; viaja al backend como ?paramType=
  viewType: 'table',
  products: ['VIVIENDA'],                  // real: [Product.VIVIENDA] (2)
  supportsFileUpload: true,                // cargue masivo Excel
  readOnly: true,                          // CA6: solo visualizacion, sin editar ni borrar
  // editButton / deleteButton: no se declaran (por defecto desactivados)
  percentage: true,                        // NO_DEFINIDO: confirmar el efecto real de esta bandera sobre OPEX_EA
  columns: [                               // NO_DEFINIDO: forma exacta de ParameterTableColumn
    { key: 'segmento', label: 'Segmento' },
    { key: 'linea', label: 'Línea' },
    { key: 'rango_plazo_inferior', label: 'Rango plazo inferior' },
    { key: 'rango_monto_inferior', label: 'Rango monto inferior' },
    { key: 'opex_ea', label: 'OPEX EA (%)' },
  ],
  excelColumns: ['Segmento', 'Línea', 'Rango_plazo_inferior', 'Rango_monto_inferior', 'OPEX_EA'], // = VALID_COLUMNS del backend
  sortFields: [                            // CA4: ascendente; texto alfabetico, numericos por valor
    { key: 'segmento', direction: 'asc' },
    { key: 'linea', direction: 'asc' },
    { key: 'rango_plazo_inferior', direction: 'asc' },
    { key: 'rango_monto_inferior', direction: 'asc' },
  ],
  catalogs: [
    'segments_catalog',                    // existe segun el molde (SEGMENTOS, TO_094)
    // NO_DEFINIDO: catalogo de lineas (VIV_002) y de plazos por producto (VIV_012); el molde lista
    // type_credit_catalog y products_catalog, pero no se sabe cual corresponde. No se inventan nombres.
  ],
};
