/**
 * MPP_002 - FRONT REAL (Angular), SNIPPET NO COMPILADO.
 * Los componentes reales `tablesPersonalParameters` y `nested-table`, y `personalParameters.service.ts`, NO estan en este
 * repositorio ni en Kora (solo se describen en molde_parametro_pricing). Esto documenta el cambio a aplicar; los nombres
 * marcados NO_DEFINIDO deben confirmarse contra el codigo real. La referencia ejecutable es front/sandbox/app.js.
 */

// 1) Configuracion unica de la grilla (aplica a TODOS los parametros porque el front es declarativo). Supuestos S002-1/S002-2.
export const GRID_PAGING_CONFIG = {
  pageSizes: [10, 30, 50],   // criterio 1
  defaultPageSize: 10,       // S002-1
  filterDebounceMs: 300,     // S002-2: debounceTime(300) sobre el control del filtro
  filterMinChars: 2,         // S002-2: no consultar con 1 caracter (vacio si consulta, para limpiar)
};

// 2) personalParameters.service.ts -> getPersonalParameter / getPersonalParameterNested: agregar los parametros al request.
//    GET get-params?paramType=<serviceType>&page=<n>&size=<10|30|50>&sort=<campo>&dir=<asc|desc>&<campo-filtro>=<texto>
export interface PagedResult<T> {
  items: T[]; page: number; page_size: number; page_sizes: number[];
  total: number; total_pages: number; sort: string; dir: 'asc' | 'desc';
}
// getPersonalParameter(serviceType, { page, size, sort, dir, filters }): Observable<PagedResult<any>>   // NO_DEFINIDO: firma real

// 3) tablesPersonalParameters (y nested-table, S002-4): reemplazar el filtrado y la paginacion locales por estado enviado al servidor.
//    - Un solo flujo: merge(page$, size$, sort$, filters$.pipe(debounceTime(300), filter(soloSiVacioOMinChars)))
//      .pipe(switchMap(estado => service.getPersonalParameter(tipo, estado)))   // switchMap cancela la consulta anterior
//    - Cambiar filtro o size -> page = 1.
//    - Paginador al pie: [length]="result.total" [pageSize]="result.page_size" [pageSizeOptions]="[10,30,50]"  (lado servidor).
//    - Orden: clic en el encabezado -> sort/dir al servidor (ya no se ordena en el cliente).
//    - ParameterTableColumn: indicar cuales columnas son ordenables (equivale a la lista blanca del backend).
