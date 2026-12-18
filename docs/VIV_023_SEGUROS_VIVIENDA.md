# HU VIV_023 Seguros Vivienda (sandbox, SF-216, Ola 3)

Rama `feature/SF-216-171226-ola3`. Tabla administrable nueva (CRUD en pantalla, **sin cargue Excel y sin borrado físico**), producto
Vivienda, tabla padre de VIV_024 (Tipo Seguros), que **no se construye** en esta entrega (bloqueada). Reutiliza la base
genérica de tablas administrables en capas MPP creada para TO_100 (ver `docs/TO_100_ESTAMENTOS.md` y `docs/CAMBIOS_POR_CAPA.md`).
Estado de cada afirmación: **VERIFICADO** = ejecutado aquí; **ESCRITO, NO EJECUTADO** = revisado a mano.
Los supuestos S023-1 a S023-4 son **de trabajo, pendientes de validar con el negocio**; S023-3 está además marcado «por confirmar».

## Qué se construyó (sandbox) y qué cambio iría en el código real
| Capa | Archivo del sandbox | Cambio en el archivo real del banco (no disponible aquí) | Validación |
| --- | --- | --- | --- |
| SQL | `db/sql/14_tbl_viv_seguros.sql` | Crear `ADMMPP.TBL_VIV_SEGUROS` (tabla de Vivienda: módulo `VIV`; `NUM_ID_SEGURO` identidad, `STR_DESCRIPCION` VARCHAR(60), `BLN_ESTADO` BIT, `STR_DESCRIPCION_LLAVE` con índice único `UQ_VIV_SEGUROS_LLAVE`, `STR_USUARIO_ACTUALIZACION`, `DTM_FECHA_ACTUALIZACION`). Sin tabla hija ni FK: VIV_024 la creará | ESCRITO, NO EJECUTADO |
| SQL | `15_vw_viv_seguros.sql`, `16_sp_crud_viv_seguros.sql` | Crear `ADMMPP_PR.VW_VIV_SEGUROS` (sin TOP ni ORDER BY) y `ADMMPP_PR.SP_CRUD_VIV_SEGUROS` (solo `C` y `U`; `D` lanza `ERR_SIN_BORRADO`; el SP valida la unicidad y emite `El seguro <descripción> ya existe.`; auditoría en la misma transacción — en el banco, la estándar `TBL_CONFIG_AUDITORIA_PARAMETROS`). **No es un SP de cargue** (sin cargue Excel): sigue el patrón de `SP_CRUD_VIV_USOS_VIVIENDA` y no los 14 pasos de `SP_MERGE_VIV_FACTOR_AJUSTE_FTP`. El script de ese patrón **no está disponible**: se desconocen la firma real, la forma de salida (fila `ok/message` o `THROW`) y la auditoría real | ESCRITO, NO EJECUTADO |
| Domain | `backend/domain/entities/parameters_home_loan/home_loan_insurance.py` (`HomeLoanInsurance`) | Crear la entidad en `parameters_home_loan/` salvo que ya exista una equivalente (no visible aquí). `estado` es `bool` (BLN_ESTADO); el JSON de la API conserva `Activo`/`Inactivo` | VERIFICADO |
| Repository | `infrastructure/repositories/home_loan_insurance_repository.py` (`HomeLoanInsuranceRepository`) + `in_memory_home_loan_insurance_repository.py` | Hereda `ParameterizedCrudSpRepository` -> `GenericCrudParametersRepository` (reutilizados por nombre); solo declara vista, SP y mapeo de columnas. Sin reglas de negocio | Doble en memoria: **VERIFICADO**. SQL: ESCRITO, NO EJECUTADO |
| Use Case | los mismos casos de uso genéricos de TO_100 (`SaveEntityParamUseCase`, `DeleteEntityParamUseCase`, `GetEntityParams...`, catálogo, auditoría); la regla «sin borrado» (`deletable=False`), Estado obligatorio y catálogo de Activos están en ellos, configurados por `config.ADMIN_PARAMETERS["seguros_vivienda"]` | Registrar `seguros_vivienda` en `param_types_registry.py` y agregar la vista a `VIEWS_BY_PARAM_TYPE_CATALOGS` para el `catalog_father` de VIV_024 | **VERIFICADO** |
| Front | `front/parameter-definitions.seguros-vivienda.snippet.ts` | Pegar en `administration/config/parameter-definitions.config.ts`: `viewType 'table'`, `editButton: true`, sin `deleteButton`, sin `supportsFileUpload`; `Estado` como select Activo/Inactivo | NO COMPILADO |
| Front (sandbox) | `front/sandbox/admin.html?table=seguros_vivienda`, `admin.js` | No aplica | Sintaxis JS con `node --check`; flujo por HTTP verificado; **no se abrió en navegador** |
| Pruebas | `tests/test_admin_seguros.py` | - | **VERIFICADO** |

## Criterios de la HU y dónde se cubren
CA1 usuario, fecha y hora de la última actualización: columnas `usuario_actualizacion` / `fecha_actualizacion` (UTC) en la grilla.
CA2 descripción única: `SaveEntityParamUseCase` (solo calcula la llave; la unicidad la valida el SP y emite el mensaje, que el repositorio propaga), mensaje S023-4. CA3 10 por página: `GetEntityParamsUseCase`. CA4 orden por Id ascendente. **CA5 (un cargue
reemplaza lo anterior): no aplica** (S023-1; reemplazar rompería los Id que referencia VIV_024). CA6 modificar registros: `PUT save-record`.
Campos: Id automático no editable, Descripción obligatoria hasta 60, Estado obligatorio Activo/Inactivo.

## Catálogo para VIV_024
`GET /api/admin/get-catalog?table=seguros_vivienda` devuelve `[{id, descripcion}]` de los seguros **Activos** (S023-3; con la
bandera `SEGURO_CATALOG_ONLY_ACTIVE=0` devuelve todos). La grilla sí muestra Activos e Inactivos (filtro opcional `estado`), de modo
que VIV_024 pueda mostrar el nombre del seguro de un Tipo Seguro ya creado aunque el seguro se haya inactivado.

## Nombres físicos (todos <= 30 caracteres)
Antes -> ahora: `ADMMPP.TBL_SEGUROS_VIVIENDA` -> `ADMMPP.TBL_VIV_SEGUROS` (15); `ADMMPP.VW_SEGUROS_VIVIENDA` -> `ADMMPP_PR.VW_VIV_SEGUROS` (14); `SP_CRUD_SEGUROS_VIVIENDA` -> `SP_CRUD_VIV_SEGUROS` (20, patrón `SP_CRUD_VIV_*`); `ID_SEGURO` -> `NUM_ID_SEGURO` (13); `DESCRIPCION` -> `STR_DESCRIPCION`; `ESTADO` (VARCHAR) -> `BLN_ESTADO` (BIT); `DESCRIPCION_LLAVE` (calculada) -> `STR_DESCRIPCION_LLAVE` (columna normal); `USUARIO_ACTUALIZACION` -> `STR_USUARIO_ACTUALIZACION` (25); `FECHA_ACTUALIZACION` -> `DTM_FECHA_ACTUALIZACION` (23); `PK_SEGUROS_VIVIENDA` -> `PK_VIV_SEGUROS`; `CK_SEGUROS_VIV_DESC` -> `CK_VIV_SEGUROS_DESC`; `CK_SEGUROS_VIV_ESTADO` eliminada (BIT); `UQ_SEGUROS_VIV_LLAVE` -> `UQ_VIV_SEGUROS_LLAVE`.

## Supuestos y decisiones
| ID | Aplicación |
| --- | --- |
| S023-1 | Sin cargue Excel: no hay endpoint de cargue para esta tabla |
| S023-2 | Sin borrado físico: `DELETE` responde 405 `SIN_BORRADO` (en `DeleteEntityParamUseCase`; el SP y el doble en memoria también lo rechazan); se da de baja con Estado = Inactivo |
| S023-3 (por confirmar) | Inactivar un seguro no toca nada más: los Tipo Seguro de VIV_024 se conservan y el seguro deja de ofrecerse en el catálogo. En el sandbox se verifica con una lista ficticia de dependientes que queda intacta; **no hay tabla de VIV_024 real para probarlo** |
| S023-4 / S0 | Mensaje `El seguro <descripción> ya existe.` (patrón `El <entidad> <descripción> ya existe.` de `SP_CRUD_VIV_*`; antes: `El registro que intenta cargar ya existe para la llave <Descripción>`), emitido por el SP, sin distinguir mayúsculas ni espacios (lectura literal: se ignoran todos los espacios; bandera `DUP_IGNORE_ALL_SPACES`) |
| Estado en el alta | El Estado es obligatorio también al crear (campo obligatorio de la HU); la pantalla propone Activo. Se acepta `activo`/`ACTIVO` y se guarda `Activo` |

## Preguntas abiertas (no inventadas)
1. S023-3: ¿qué debe pasar si se **reactiva** el seguro (vuelve al catálogo sin más) y si se quiere **editar** un Tipo Seguro cuyo seguro está inactivo?
2. «Mostrar los registros vigentes»: ¿la grilla muestra también los Inactivos (supuesto) o solo los Activos?
3. ¿Hay seguros ya existentes en la base (carga inicial) que deban migrarse a esta tabla, y con qué Estado?
4. ¿Se puede inactivar un seguro que ya tiene Tipo Seguro vigentes, o debe avisarse al usuario? (la HU no lo dice; no se agregó aviso)
5. «Sin distinguir espacios» (igual que en TO_100) y formato de la auditoría real.
6. Dónde se muestra la auditoría de esta tabla en el banco (la HU solo pide usuario/fecha/hora de la última actualización).

## Guía de pruebas manuales
Prerrequisito: `python3 backend/local_runner.py` y abrir `http://127.0.0.1:8077/admin.html?table=seguros_vivienda`. Arranca con 11
seguros ficticios (`SEGURO FICTICIO A` a `K`; el K está Inactivo).
| # | Caso | Pasos | Resultado esperado |
| --- | --- | --- | --- |
| 1 | Grilla | Abrir la pantalla | 10 filas, «Página 1 de 2 (11 registros)», orden por Id, con Estado, usuario y fecha/hora UTC de la última actualización; no hay botón Eliminar |
| 2 | Filtros | Escribir `ficticio c`; luego elegir Estado = Inactivo | 1 registro en cada caso |
| 3 | Crear | Descripción `Seguro de vida`, Estado Activo, Guardar | «Registro creado con ID 12»; el Id no es editable |
| 4 | Duplicado | Crear `SEGURO DE VIDA` y `Seguro deVida` | `El seguro SEGURO DE VIDA ya existe.` (y la misma forma con la otra escritura digitada); no se crea |
| 5 | Vacío / largo / sin estado | Descripción vacía; 61 caracteres | Errores de descripción obligatoria / máximo 60 |
| 6 | Editar | Editar el ID 12, cambiar la descripción, Guardar | «Registro actualizado»; cambian usuario y fecha de actualización |
| 7 | Inactivar | Editar el ID 12, Estado = Inactivo | Sigue en la grilla como Inactivo (no se borra) |
| 8 | Sin borrado | `curl -X DELETE "http://127.0.0.1:8077/api/admin/delete-record?table=seguros_vivienda&id=12"` | HTTP 405 `SIN_BORRADO`; el registro sigue |
| 9 | Catálogo | `curl "http://127.0.0.1:8077/api/admin/get-catalog?table=seguros_vivienda"` | Solo los Activos (K y el 12 inactivo no aparecen) |
| 10 | Auditoría | `curl "http://127.0.0.1:8077/api/admin/get-audit?table=seguros_vivienda"` o el botón de la pantalla | CREAR / EDITAR con valor anterior y nuevo (la inactivación aparece como EDITAR Activo → Inactivo) |

## Lo que NO se pudo validar sin el banco
Todo lo de `docs/TO_100_ESTAMENTOS.md` (SQL Server, Azure Functions, Angular, autenticación, auditoría real), más: el comportamiento
real del `catalog_father` en el módulo Angular, la tabla real de VIV_024 y la conservación de sus filas al inactivar (aquí
simulada con una lista ficticia), y la validación del negocio de S023-3.

Pruebas automáticas: `python3 -m unittest discover -s tests -v`.
