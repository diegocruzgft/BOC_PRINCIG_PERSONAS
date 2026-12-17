/**
 * FRONT REAL (Angular) - SNIPPET, NO COMPILADO. GENERADO por tools/generar_snippet_front.py desde backend/mpp_opex/specs.py.
 * VIV_015 CoR por Score Vivienda. El archivo real `parameter-definitions.config.ts` NO esta en este repositorio ni en Kora (solo el molde descrito en
 * Kora > par_metros_pricing_personas_historias_de > molde_parametro_pricing). Esta entrada sigue esa forma; los tipos, imports y
 * catalogos marcados NO_DEFINIDO deben confirmarse contra el codigo real. Pegar el objeto en el arreglo del archivo real.
 */
// import { ParameterDefinition } from '...';   // NO_DEFINIDO: ruta real del tipo

export const COR_SCORE_VIVIENDA_DEFINITION /* : ParameterDefinition */ = {
  name: 'CoR por Score Vivienda',
  serviceType: 'cor_score_vivienda',   // NO_DEFINIDO D7: nombre del tipo; viaja al backend como ?paramType=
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
    { key: 'rango_score_inferior', label: 'Rango score inferior' },
    { key: 'subrogacion', label: 'Subrogación' },
    { key: 'estado_garantia', label: 'Estado garantía' },
    { key: 'cor_score_ea', label: 'CoR Score EA' },
  ],
  excelColumns: ['Segmento', 'Línea', 'Rango_plazo_inferior', 'Rango_monto_inferior', 'Rango_score_inferior', 'Subrogación', 'Estado_garantía', 'COR_Score_EA'], // = VALID_COLUMNS del backend
  sortFields: [             // orden ascendente de la HU; texto alfabetico, numericos por valor
    { key: 'segmento', direction: 'asc' },
    { key: 'linea', direction: 'asc' },
    { key: 'rango_monto_inferior', direction: 'asc' },
    { key: 'rango_score_inferior', direction: 'asc' },
    { key: 'subrogacion', direction: 'asc' },
    { key: 'estado_garantia', direction: 'asc' },
    { key: 'rango_plazo_inferior', direction: 'asc' },
  ],
  catalogs: [
    'segments_catalog',   // segmento
    // NO_DEFINIDO: catalogo del front para linea (lineas); no se inventan nombres
    // NO_DEFINIDO: catalogo del front para estado_garantia (estados_garantia); no se inventan nombres
  ],
};
