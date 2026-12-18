/**
 * FRONT REAL (Angular) - SNIPPET NO COMPILADO. Ajustes de configuracion de TO_113 y TO_115 (Ola 1, SF-216).
 * Los archivos reales (`personal/config/parameter-definitions.config.ts` y `personal/administration/config/parameter-definitions.config.ts`)
 * NO estan en este repositorio ni en Kora; se parte de la forma de `ParameterDefinition` descrita en molde_parametro_pricing.
 * Lo marcado NO_DEFINIDO debe confirmarse contra el codigo real. Son MODIFICACIONES a entradas existentes, no entradas nuevas.
 */

// ---- TO_113: entrada existente `currentDeposists_percentageAv` (viewType 'single-form', LI) -------------------------------
// Cambio: bloque de solo lectura "Ultimo cargue" encima o junto al formulario. El formulario y sus validaciones NO cambian.
export const TO_113_CAMBIOS = {
  serviceType: 'currentDeposists_percentageAv',
  // NO_DEFINIDO: nombre real de la propiedad para una vista de solo lectura en 'single-form' (puede requerir un componente nuevo)
  lastLoadView: {
    fields: [
      { key: 'ultimo_cargue.fecha_hora', label: 'Fecha del ultimo cargue', type: 'datetime' },
      { key: 'ultimo_cargue.usuario', label: 'Usuario', type: 'text' },
      { key: 'ultimo_cargue.valor', label: 'Ultimo valor guardado (%)', type: 'number', isPercentage: true },
    ],
    emptyMessage: 'Aun no hay cargues registrados para este parametro',  // por confirmar con el negocio
    // sin sortFields (la HU no pide ordenamiento)
  },
};

// ---- TO_115: tabla administrable "Segmento especial" (administration/config) -------------------------------------------------
// Cambios: 1) ocultar "Id Segmento Especial" de la grilla; 2) orden por Descripcion ASC (grilla y listas); 3) filtro por Descripcion al escribir.
export const TO_115_CAMBIOS = {
  columns: [
    // { key: 'id', label: 'Id Segmento Especial' },   <- QUITAR de la grilla (el campo sigue en el modelo para edicion y listas)
    { key: 'descripcion', label: 'Descripción', sortable: true, filterable: true },
  ],
  sortFields: [{ key: 'descripcion', direction: 'asc' }],   // grilla Y listas (catalogo que consume la tabla)
  // Filtro: usa el comportamiento comun de MPP_002 (debounce 300 ms, minimo 2 caracteres, consulta al servidor); ver grid-server-paging.snippet.ts
};
