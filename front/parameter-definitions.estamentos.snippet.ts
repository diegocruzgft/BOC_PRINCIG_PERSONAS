/**
 * FRONT REAL (Angular) - SNIPPET, NO COMPILADO. HU TO_100 Estamentos.
 * Va en `.../parameters/personal/administration/config/parameter-definitions.config.ts` (tablas administrables, molde:
 * Kora > par_metros_pricing_personas_historias_de > molde_parametro_pricing). Tipos, imports y nombres marcados
 * NO_DEFINIDO deben confirmarse contra el codigo real (que no esta en este repositorio). La pantalla de
 * front/sandbox/admin.html es otra cosa: NO es codigo del modulo financiero.
 */
// import { ParameterDefinition } from '...';   // NO_DEFINIDO: ruta real del tipo
// import { Product } from '...';               // NO_DEFINIDO: enum con LIBRE_INVERSION(1) segun el molde

export const ESTAMENTOS_ADMIN_DEFINITION /* : ParameterDefinition */ = {
  name: 'Estamentos',
  serviceType: 'estamentos',               // NO_DEFINIDO: llave real; viaja como ?paramType= (en el sandbox: ?table=)
  viewType: 'table',                       // tabla administrable: sin cargue de archivo
  products: ['LIBRE_INVERSION'],           // S100-4; real: [Product.LIBRE_INVERSION]
  supportsFileUpload: false,
  readOnly: false,
  editButton: true,                        // actualizar el registro seleccionado y crear nuevos
  deleteButton: true,                      // eliminar con validacion de uso (backend; mensaje S100-2)
  columns: [                               // NO_DEFINIDO: forma exacta de ParameterTableColumn
    { key: 'id', label: 'ID_ESTAMENTOS' },      // no editable; consecutivo automatico
    { key: 'descripcion', label: 'DESCRIPCION' },
  ],
  fields: [                                // NO_DEFINIDO: forma exacta de FieldConfig
    { key: 'descripcion', label: 'Descripción', type: 'text', required: true, max: 100 },
  ],
  sortFields: [{ key: 'id', direction: 'asc' }],   // orden por ID_ESTAMENTOS ascendente
  // 10 registros por pagina con navegador; busqueda por Descripcion que filtra mientras se escribe (criterios de la HU)
  catalogs: [],                            // el catalogo de estamentos lo consumen los parametros de tasa optima (NO_DEFINIDO: nombre del catalogo real)
};
