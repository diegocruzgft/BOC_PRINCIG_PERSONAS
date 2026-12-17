/**
 * FRONT REAL (Angular) - SNIPPET, NO COMPILADO. HU VIV_023 Seguros Vivienda.
 * Va en `.../parameters/personal/administration/config/parameter-definitions.config.ts` (tablas administrables, molde:
 * Kora > par_metros_pricing_personas_historias_de > molde_parametro_pricing). Tipos, imports y nombres marcados
 * NO_DEFINIDO deben confirmarse contra el codigo real (que no esta en este repositorio).
 */
// import { ParameterDefinition } from '...';   // NO_DEFINIDO: ruta real del tipo
// import { Product } from '...';               // NO_DEFINIDO: enum con VIVIENDA(2) segun el molde

export const SEGUROS_VIVIENDA_ADMIN_DEFINITION /* : ParameterDefinition */ = {
  name: 'Seguros Vivienda',
  serviceType: 'seguros_vivienda',         // NO_DEFINIDO: llave real; viaja como ?paramType= (en el sandbox: ?table=)
  viewType: 'table',
  products: ['VIVIENDA'],                  // real: [Product.VIVIENDA] (2)
  supportsFileUpload: false,               // S023-1: sin cargue Excel (el reemplazo total romperia los Id que usa VIV_024)
  readOnly: false,
  editButton: true,                        // crear y actualizar (incluye pasar a Inactivo)
  deleteButton: false,                     // S023-2: sin borrado fisico
  columns: [                               // NO_DEFINIDO: forma exacta de ParameterTableColumn
    { key: 'id', label: 'Id seguro' },
    { key: 'descripcion', label: 'Descripción' },
    { key: 'estado', label: 'Estado' },
    { key: 'usuario_actualizacion', label: 'Usuario última actualización' },   // CA1
    { key: 'fecha_actualizacion', label: 'Fecha y hora última actualización' },
  ],
  fields: [                                // NO_DEFINIDO: forma exacta de FieldConfig
    { key: 'descripcion', label: 'Descripción', type: 'text', required: true, max: 60 },
    { key: 'estado', label: 'Estado', type: 'select', required: true, options: ['Activo', 'Inactivo'] },
  ],
  sortFields: [{ key: 'id', direction: 'asc' }],   // CA4: Id Seguro ascendente; 10 por pagina (CA3)
  catalogs: [],
};

// Lo consume VIV_024 (no construida): en su campo `Seguro` usar `catalog_father` apuntando a este catalogo
// (backend: GET get-catalog; solo seguros Activos para crear nuevas categorias, S023-3 por confirmar).
