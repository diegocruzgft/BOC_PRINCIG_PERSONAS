/**
 * FRONT REAL (Angular) - SNIPPET, NO COMPILADO. HU TO_114. El archivo real `parameter-definitions.config.ts`
 * (shared/components/parameters/personal/config/) NO esta en este repositorio: esto es el CAMBIO a aplicar a la entrada
 * existente `special_segments` (hoy "Tasas Segmentos especiales", Excel solo lectura, LI). Campos marcados NO_DEFINIDO: confirmar.
 */
export const SPECIAL_SEGMENTS_DEFINITION_CHANGES /* Partial<ParameterDefinition> */ = {
  name: 'Tasas segmentos especiales',     // criterio 1: renombrar (distingue de la tabla administrable "Segmento especial")
  serviceType: 'special_segments',        // SIN CAMBIO
  viewType: 'table',                      // SIN CAMBIO
  supportsFileUpload: true,               // SIN CAMBIO
  readOnly: true,                         // criterio 3: grilla de solo consulta; 10 por pagina
  sortFields: [                           // criterio 4: ascendente
    { key: 'segmento_especial', direction: 'asc' }, { key: 'segmento', direction: 'asc' }, { key: 'destino', direction: 'asc' },
    { key: 'seguro_cuota_protegida', direction: 'asc' }, { key: 'seguro_vive_la_vida', direction: 'asc' },
  ],
  // criterio 4: filtro mientras se escribe sobre las mismas 5 columnas. NO_DEFINIDO: nombre real de la propiedad de filtro de ParameterTableColumn
  // (p. ej. `filterable: true` en cada columna); no se inventa.
  filterableColumns: ['segmento_especial', 'segmento', 'destino', 'seguro_cuota_protegida', 'seguro_vive_la_vida'],
  catalogs: ['special_segments_admin', 'segments_catalog', 'destinations_catalog'], // S114-3 (POR CONFIRMAR); nombres de catalogo segun el molde
  excelColumns: ['SEGMENTO ESPECIAL', 'SEGMENTO', 'DESTINO', 'SEGURO CUOTA PROTEGIDA', 'SEGURO VIVE LA VIDA',
                 'TASA ESPECIAL MV', 'FECHA VIGENCIA', 'ESTADO'],                      // = CONFIG_JSON_SPECIAL_SEGMENTS (S114-2)
};
// Ademas: buscar en el front toda cadena fija "Tasas Segmentos especiales" / "Segmentos especiales" que designe este parametro (menu, titulos, mensajes).
