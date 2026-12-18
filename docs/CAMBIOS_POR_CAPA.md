# Cambios por capa y su validación - HU VIV_018 OPEX Vivienda (sandbox, SF-216)

Estado de cada afirmación: **VERIFICADO** = ejecutado aquí; **ESCRITO, NO EJECUTADO** = revisado a mano, sin entorno para correrlo.

| Capa | Cambio | Validación |
| --- | --- | --- |
| **SQL** (`db/sql/`) | Esquemas `ADMMPP`/`ADMMPP_PR`; réplica sandbox de `TBL_PRODUCTOS`, `TBL_PRODUCTO_PLAZOS` y `TBL_CONF_GRID` (en la BD real ya existen; la columna de enlace `NUM_ID_PRODUCTO` es un supuesto) y catálogos ficticios `TBL_SEGMENTOS`, `TBL_VIV_LINEAS_CREDITO`; `TBL_VIV_TASAS_OPEX` (id identity, catálogos por ID, OPEX como fracción, llave única de 4 campos); `ADMMPP_PR.VW_VIV_TASAS_OPEX`; `ADMMPP_PR.SP_MERGE_VIV_TASAS_OPEX` (patrón del SP real: `@items_json`, `@truncate`, salida `ok/message/insertados/actualizados/afectados`, 14 pasos, mensaje de duplicado S0 v2); fila `viv_opex` de `TBL_CONF_GRID` (`06_tbl_conf_grid_viv_opex.sql`). **Sin auditoría de OPEX**: se retiraron `TBL_VIV_AUDITORIA_TASAS_OPEX` y el SP de rechazo, porque la HU no la exige (el último cargue sale de la tabla) | **ESCRITO, NO EJECUTADO** (sin SQL Server). La lógica está reproducida en el doble en memoria del SP; `tests/test_sp_contract.py` vigila que no diverjan (texto) |
| **Backend** (`backend/`, capas MPP) | **API**: `api/viv_opex_controller.py` (`get-params` y `load-params`; el registro de tipos `LOAD_USE_CASES` apunta a `LoadVivOpexUseCase` y traduce su `AppError` a HTTP) y `api/viv_opex_blueprint.py`; **Use Case**: `load_viv_opex_use_case.py` (`LoadVivOpexUseCase`, plantilla de cargue; el SP valida) y `get_viv_opex_params_use_case.py`; **Repository**: `viv_opex_repository.py` (plantilla), `viv_opex_grid_repository.py` (lecturas de la grilla) y el doble en memoria `in_memory_viv_opex_repository.py` + `in_memory_sp_merge_viv_tasas_opex.py`; **Domain**: `VivOpex`, `SpLoadResult`; sustitutos de sandbox de la plantilla en `utils/` e `infrastructure/repositories/` (`generic_bulk_repository.py`, `sql_server_db.py`); `config.py`, `dependencies.py`, `local_runner.py`. La versión anterior de VIV_018 (entidad, caso de uso, repositorio y doble con nombres `...HomeLoan`, entidad de auditoría y `get-audit`) se retiró: queda UNA sola versión | Casos de uso, endpoints y runner HTTP: **VERIFICADO** (103 pruebas `unittest`, `PYTHONPATH=backend`). Adaptador SQL y `function_app.py`: **ESCRITOS, NO EJECUTADOS** |
| **Front** (`front/`) | Entrada `ParameterDefinition` (`viewType 'table'`, `products ['VIVIENDA']`, `supportsFileUpload`, `readOnly`, `excelColumns`, `sortFields`, `catalogs`) como snippet; pantalla sandbox HTML+JS (grilla 10/página, 4 filtros, último cargue, cargue Excel) | Snippet: **NO COMPILADO** (el archivo real y su tipo no existen aquí). Pantalla: sintaxis JS comprobada con `node --check` y flujo comprobado vía HTTP con el runner; **no se abrió en un navegador** |
| **Pruebas** (`tests/`) | 34 pruebas; 6 Excel ficticios reproducibles; lector/escritor xlsx propios | **VERIFICADO** |

## Reglas de la HU y dónde se cubren
CA1 último cargue: `get_last_load` / `ultimo_cargue`. CA2 duplicado: `validate_file` en el caso de uso de cargue (mensaje S0) y SP. CA3 10/página y
filtros: `GetVivOpexParamsUseCase` + `get_all` del repositorio. CA4 orden: repositorio (la vista ya no ordena). CA5 reemplazo total solo si todo valida: `@truncate = 1` en el SP (transacción).
CA6 solo lectura: no hay endpoints de edición/borrado. Regla 7 catálogos contra base: `get_catalogs` (el repositorio los lee; el caso de uso decide).

## Estándares MPP aplicados (refactor SF-216, rama 181226)
BD: esquema de datos `ADMMPP`, de programas `ADMMPP_PR` (vista y SP); `TBL_<PLURAL>`, módulo `VIV` en las no generales; prefijos `STR_/NUM_/DTM_/BLN_`; todo nombre <= 30 caracteres (`SP_MERGE_VIV_RECHAZ_TASAS_OPEX` = 30, se quitó la vocal final de RECHAZO); vistas sin límite de filas; SP marcados «por alinear con SP_MERGE_VIV_FACTOR_AJUSTE_FTP». Backend: API -> Use Case -> Repository -> Domain, sin SQL en el caso de uso ni negocio en el repositorio; el contrato HTTP no cambió.

Cambios a aplicar en los archivos reales del banco (no disponibles aquí): registrar el tipo `opex_vivienda` en el despacho de `load_opex_params_use_case.py` (o reutilizar su `execute()` con la nueva clase); reemplazar la auditoría propuesta por `FileLoadControlRepository` / `TBL_CONFIG_AUDITORIA_PARAMETROS`; evaluar `generic_bulk_repository.py` frente a `SP_MERGE_VIV_TASAS_OPEX`; añadir `VIEWS_BY_PARAM_TYPE["opex_vivienda"] = "ADMMPP_PR.VW_VIV_TASAS_OPEX"`.

## Decisiones NO_DEFINIDO y cómo se manejaron (nada inventado: mínimo de la petición o configurable)
| ID | Tema | Manejo en el sandbox |
| --- | --- | --- |
| D7/D8 | Nombre del tipo y nuevo vs adaptar | Tipo nuevo `opex_vivienda` (recomendación del informe); ver `PUNTO_TECNICO_OPEX_VIVIENDA.md`. Cambiable en `config.PARAM_TYPE` |
| D9/S0 | Mensaje de duplicado | Texto fijo de la petición; **pendiente de validación del negocio**; una sola constante (`DUP_MESSAGE`) |
| D10 | Rango de `Rango_plazo_inferior` y tope de monto | Sin tope más allá de entero >= 0 y del tipo de dato (INT / BIGINT); el plazo debe existir en `PRODUCTO_PLAZOS` del producto |
| D11 | Coherencia de rangos (solape/huecos) | No se valida (solo llave única) |
| D12 | Plazo contra producto/plazos | Se valida contra la tabla para el producto `PRODUCTO_VIVIENDA` (variable de entorno, por defecto `VIVIENDA`) |
| D13 | Formato OPEX_EA y nombres de columna | Se acepta `12.5` y `12.5%` como **12,5 puntos porcentuales** (0.125 = 0,125 %; no se convierten fracciones); coma decimal rechazada; máx. 4 decimales (constante en el SP); nombres exactos de la HU (`Segmento`, `Línea`, `Rango_plazo_inferior`, `Rango_monto_inferior`, `OPEX_EA`) comparados tras recortar espacios y normalizar Unicode, sensibles a mayúsculas; celda vacía = valor ausente. Segmento/Línea se comparan sin distinguir mayúsculas (como la colación por defecto de SQL Server) y se guarda la escritura del catálogo |
| D14 | Auditoría | **Retirada** para OPEX: la HU no la exige; el último cargue (CA1) sale de la tabla. (La auditoría de TO_100 y VIV_023 no cambia.) |
| D15 | Zona horaria/formato | UTC, `AAAA-MM-DDThh:mm:ssZ`; usuario por cabecera `X-Usuario` o `SANDBOX_DEFAULT_USER` (ficticio) |
| D16 | Archivos > 20.000 filas | Sin Blob; solo ruta síncrona con límite `MAX_UPLOAD_BYTES` (10 MB) |
| D17 | Filtros | Texto: «contiene», sin distinguir mayúsculas; numéricos: igualdad; en SQL (OFFSET/FETCH); sin retardo de 300 ms ni mínimo de caracteres (MPP_002 no construido) |
| D18 | Errores distintos del duplicado | Estructura del Excel y entidad: primer error con fila; datos: un solo mensaje del SP |
| D2/D3 | Versiones | No definidas; Python 3.9 estándar usado aquí |

## Lo que NO se pudo validar sin el banco
DDL real de `TBL/VW_TASAS_OPEX` y `SP_MERGE_TASAS_OPEX` y si sirven para Vivienda; DDL real de auditoría y control de cargues;
ejecución en SQL Server (sintaxis, `OPENJSON`, colación, rendimiento); runtime de Azure Functions; compilación Angular y
`ParameterDefinition` real; autenticación Azure AD/APIM y roles (gap T2); catálogos reales (TO_094, VIV_002, VIV_012);
volúmenes y archivos > 20.000 filas; Jenkins/Checkmarx; despliegue; validación del negocio del mensaje S0.
Limitación de seguridad: el runner y `function_app.py` no autentican (el real depende de APIM); no exponer fuera de pruebas.

## Tablas administrables (TO_100 Estamentos, VIV_023 Seguros Vivienda): base común en capas MPP
Sustituye al paquete `backend/mpp_admin/` (puerto + adaptadores, capa extra). Estructura: **API** `api/admin_params_controller.py` y `admin_params_blueprint.py`; **Use Case** `save_entity_param_use_case.py`, `delete_entity_param_use_case.py`, `get_entity_params_use_case.py`, `get_entity_param_catalog_use_case.py`, `get_entity_param_audit_use_case.py`; **Repository** `generic_crud_parameters_repository.py` (lecturas), `parameterized_crud_sp_repository.py` (escrituras por SP) y un repositorio por entidad que los hereda; doble en memoria `in_memory_crud_parameters_repository.py`; **Domain** `parameters_administration/` (`Estamento`, `ParameterAudit`) y `parameters_home_loan/` (Vivienda); `domain/exceptions.py` (`BusinessRuleError`, `DuplicateKeyError`, `RecordNotFoundError`). Reglas de negocio (obligatoriedad, largo, Estado, unicidad sin mayúsculas ni espacios, mensaje de duplicado, bloqueo de eliminación en uso, sin borrado, catálogo de activos) en los casos de uso; el repositorio solo consulta y escribe.
Cambios a aplicar en los archivos reales: verificar que `generic_crud_parameters_repository.py`, `parameterized_crud_sp_repository.py` y `save_entity_param_use_case.py` del banco cubran lo que hacen los sustitutos de este repo (lecturas paginadas por vista, escritura por SP `SP_CRUD_*` con `@LLAVE`, resultado de una fila, mensaje de duplicado tomado del error del SP) y extenderlos en vez de copiar; registrar `estamentos` y `seguros_vivienda` en `param_types_registry.py`; la auditoría propuesta `TBL_AUDITORIA_ADMIN_TABLAS` se reemplaza por `TBL_CONFIG_AUDITORIA_PARAMETROS`.

Alineación al SP real (SF-216, rama 181226-ola3): TO_100 y VIV_023 son tablas administrables **sin cargue**, por lo que sus SP no siguen los 14 pasos de cargue; se llaman `SP_CRUD_ESTAMENTOS` y `SP_CRUD_VIV_SEGUROS` (patrón `SP_CRUD_VIV_*`), se quitó la marca «por alinear» y el SP emite el mensaje de duplicado (TO_100: texto literal de la HU; VIV_023: `El seguro <descripción> ya existe.`). El caso de uso ya no consulta la unicidad ni la existencia (lo hace el SP). No validado: el SQL no se ejecutó, y la extracción del mensaje del error de pyodbc es una suposición. Las secciones de arriba sobre VIV_018 describen el estado previo de esta rama y no se tocaron en esta ola.
