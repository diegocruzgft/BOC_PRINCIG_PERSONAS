/**
 * FRONT REAL (Angular) - SNIPPET, NO COMPILADO. HU TO_116. CAMBIO a la entrada existente `commercial_plant`
 * ("Planta comercial personas", Excel solo lectura, LI) en `parameter-definitions.config.ts`. El archivo real no esta aqui.
 */
export const COMMERCIAL_PLANT_DEFINITION_CHANGES /* Partial<ParameterDefinition> */ = {
  sortFields: [{ key: 'ZONA COMERCIAL' /* NO_DEFINIDO: clave real de la columna en la grilla */, direction: 'asc' }], // criterio 2
  // NO CAMBIAR: columns / excelColumns / orden de columnas (nota de la HU): CODIGO DEL COMERCIAL, USUARIO COMERCIAL ORIGINADOR, ZONA COMERCIAL
  // (S116-2). Demas definiciones de TO_090 (cuyo texto no esta en Kora): sin cambio (S116-3).
};
// El mensaje de error de duplicado lo devuelve el backend tal como lo da el SP real SP_INSERT_PLANTA_COMERCIAL (sin llave ni filas):
// "El archivo contiene códigos comerciales duplicados."; el front solo debe mostrarlo. NO_DEFINIDO: forma exacta en que el componente real pinta los errores del cargue.
