/**
 * FRONT REAL (Angular) - SNIPPET, NO COMPILADO. GENERADO por tools/generar_snippet_front.py desde backend/mpp_opex/specs.py.
 * VIV_014 Factor Ajuste FTP Vivienda. El archivo real `parameter-definitions.config.ts` NO esta en este repositorio ni en Kora (solo el molde descrito en
 * Kora > par_metros_pricing_personas_historias_de > molde_parametro_pricing). Esta entrada sigue esa forma; los tipos, imports y
 * catalogos marcados NO_DEFINIDO deben confirmarse contra el codigo real. Pegar el objeto en el arreglo del archivo real.
 */
// import { ParameterDefinition } from '...';   // NO_DEFINIDO: ruta real del tipo

export const FACTOR_AJUSTE_FTP_VIVIENDA_DEFINITION /* : ParameterDefinition */ = {
  name: 'Factor Ajuste FTP Vivienda',
  serviceType: 'factor_ajuste_ftp_vivienda',   // NO_DEFINIDO D7: nombre del tipo; viaja al backend como ?paramType=
  viewType: 'table',
  products: ['VIVIENDA'],   // real: [Product.VIVIENDA] (2)
  supportsFileUpload: true, // cargue masivo Excel
  editButton: true,         // CA6/S014-2: edicion manual de registros existentes; sin deleteButton (no se eliminan a mano)
  percentage: true,         // NO_DEFINIDO: confirmar el efecto real de esta bandera sobre las columnas porcentaje
  columns: [                // NO_DEFINIDO: forma exacta de ParameterTableColumn
    { key: 'producto', label: 'Producto' },
    { key: 'tipo_tasa', label: 'Tipo Tasa' },
    { key: 'plazo', label: 'Plazo' },
    { key: 'factor_ajuste_ftp', label: 'Factor Ajuste FTP' },
  ],
  excelColumns: ['Producto', 'Tipo Tasa', 'Plazo', 'Factor Ajuste FTP'], // = VALID_COLUMNS del backend
  sortFields: [             // orden ascendente de la HU; texto alfabetico, numericos por valor
    { key: 'producto', direction: 'asc' },
    { key: 'tipo_tasa', direction: 'asc' },
    { key: 'plazo', direction: 'asc' },
  ],
  catalogs: [
    'products_catalog',   // producto
    // NO_DEFINIDO: catalogo del front para tipo_tasa (tipos_tasa); no se inventan nombres
  ],
};
