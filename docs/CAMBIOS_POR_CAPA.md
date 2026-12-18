# Cambios por capa y su validación - HU VIV_018 OPEX Vivienda (sandbox, SF-216)

Estado de cada afirmación: **VERIFICADO** = ejecutado aquí; **ESCRITO, NO EJECUTADO** = revisado a mano, sin entorno para correrlo.

| Capa | Cambio | Validación |
| --- | --- | --- |
| **SQL** (`db/sql/`) | Esquemas `ADMMPP`/`ADMMPP_PR`; tablas de apoyo ficticias `TBL_SEGMENTOS`, `TBL_VIV_LINEAS_CREDITO`, `TBL_VIV_PRODUCTO_PLAZOS`; `TBL_VIV_TASAS_OPEX` (columnas con prefijo de tipo `STR_/NUM_/DTM_`, llave de 4 campos, CHECK 0..100 y >= 0, FK a catálogos); `ADMMPP_PR.VW_VIV_TASAS_OPEX` (sin TOP ni límite de filas; el orden lo aplica el repositorio); `ADMMPP_PR.SP_MERGE_VIV_TASAS_OPEX` (por alinear con `SP_MERGE_VIV_FACTOR_AJUSTE_FTP`; JSON vía `OPENJSON` con claves = columnas físicas, reemplazo total en una transacción con `XACT_ABORT` y `ROLLBACK`, revalida catálogos, duplicados y rangos); auditoría `TBL_VIV_AUDITORIA_TASAS_OPEX` + `SP_MERGE_VIV_RECHAZ_TASAS_OPEX` (**estructura propuesta, DDL real no encontrado en Kora**) | **ESCRITO, NO EJECUTADO** (sin SQL Server). La lógica equivalente sí está probada en Python |
| **Backend** (`backend/`, capas MPP) | **API**: `api/opex_home_loan_controller.py` (3 endpoints, solo HTTP <-> caso de uso) y `api/opex_home_loan_blueprint.py` registrado en `function_app.py`; **Use Case** (`application/use_cases/`): `load_opex_home_loan_params_use_case.py` (`LoadOpexHomeLoanParamsUseCase`, con TODAS las reglas de negocio de validación), `get_opex_home_loan_params_use_case.py`, `get_opex_home_loan_audit_use_case.py`; **Repository** (`infrastructure/repositories/`): `opex_home_loan_repository.py` (`OpexHomeLoanRepository`, SQL Server/pyodbc, mapeo explícito columna física -> atributo) y su doble en memoria `in_memory_opex_home_loan_repository.py`; **Domain** (`domain/entities/parameters_home_loan/`): `OpexHomeLoan`, `OpexHomeLoanAudit`, `HomeLoanCatalogs`; `domain/exceptions.py`; `config.py` (`CONFIG_JSON_OPEX_VIVIENDA`, `VIEWS_BY_PARAM_TYPE`); `dependencies.py` (raíz de composición); `utils/xlsx_reader.py`; `local_runner.py`. Se eliminaron `ports.py` y `adapters/` (capa extra) | Casos de uso, endpoints y runner HTTP: **VERIFICADO** (34 pruebas `unittest`, `PYTHONPATH=backend`). Adaptador SQL y `function_app.py`: **ESCRITOS, NO EJECUTADOS** |
| **Front** (`front/`) | Entrada `ParameterDefinition` (`viewType 'table'`, `products ['VIVIENDA']`, `supportsFileUpload`, `readOnly`, `excelColumns`, `sortFields`, `catalogs`) como snippet; pantalla sandbox HTML+JS (grilla 10/página, 4 filtros, último cargue, cargue Excel) | Snippet: **NO COMPILADO** (el archivo real y su tipo no existen aquí). Pantalla: sintaxis JS comprobada con `node --check` y flujo comprobado vía HTTP con el runner; **no se abrió en un navegador** |
| **Pruebas** (`tests/`) | 34 pruebas; 6 Excel ficticios reproducibles; lector/escritor xlsx propios | **VERIFICADO** |

## Reglas de la HU y dónde se cubren
CA1 último cargue: `get_last_load` / `ultimo_cargue`. CA2 duplicado: `validate_file` en el caso de uso de cargue (mensaje S0) y SP. CA3 10/página y
filtros: `GetOpexHomeLoanParamsUseCase` + `get_all` del repositorio. CA4 orden: repositorio (la vista ya no ordena). CA5 reemplazo total solo si todo valida: `replace_all` atómico.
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
| D13 | Formato OPEX_EA y nombres de columna | Se acepta `12.5` y `12.5%` como **12,5 puntos porcentuales** (0.125 = 0,125 %; no se convierten fracciones); coma decimal rechazada; máx. 4 decimales (`OPEX_EA_MAX_DECIMALS`, regla común de Kora); nombres exactos de la HU (`Segmento`, `Línea`, `Rango_plazo_inferior`, `Rango_monto_inferior`, `OPEX_EA`) comparados tras recortar espacios y normalizar Unicode, sensibles a mayúsculas; celda vacía = valor ausente. Segmento/Línea se comparan sin distinguir mayúsculas (como la colación por defecto de SQL Server) y se guarda la escritura del catálogo |
| D14 | Auditoría | Estructura propia, rotulada como propuesta; se audita también el cargue rechazado |
| D15 | Zona horaria/formato | UTC, `AAAA-MM-DDThh:mm:ssZ`; usuario por cabecera `X-Usuario` o `SANDBOX_DEFAULT_USER` (ficticio) |
| D16 | Archivos > 20.000 filas | Sin Blob; solo ruta síncrona con límite `MAX_UPLOAD_BYTES` (10 MB) |
| D17 | Filtros | Texto: «contiene», sin distinguir mayúsculas; numéricos: igualdad; en SQL (OFFSET/FETCH); sin retardo de 300 ms ni mínimo de caracteres (MPP_002 no construido) |
| D18 | Errores distintos del duplicado | Se informan todos (hasta `MAX_ERRORS_REPORTED`, 100) con códigos propios y fila de Excel; textos provisionales |
| D2/D3 | Versiones | No definidas; Python 3.9 estándar usado aquí |

## Lo que NO se pudo validar sin el banco
DDL real de `TBL/VW_TASAS_OPEX` y `SP_MERGE_TASAS_OPEX` y si sirven para Vivienda; DDL real de auditoría y control de cargues;
ejecución en SQL Server (sintaxis, `OPENJSON`, colación, rendimiento); runtime de Azure Functions; compilación Angular y
`ParameterDefinition` real; autenticación Azure AD/APIM y roles (gap T2); catálogos reales (TO_094, VIV_002, VIV_012);
volúmenes y archivos > 20.000 filas; Jenkins/Checkmarx; despliegue; validación del negocio del mensaje S0.
Limitación de seguridad: el runner y `function_app.py` no autentican (el real depende de APIM); no exponer fuera de pruebas.

---

# HU MPP_002 Evolución Grid (Ola 1, SF-216) - paginación, orden y filtro en el servidor

Transversal: aplica a todos los parámetros tipo grilla, incluida la grilla anidada. Supuestos aplicados (pendientes de validar
con el negocio): **S002-1** página por defecto 10 con opciones 30 y 50; **S002-2** filtro tras 300 ms sin teclear y desde 2
caracteres, al cambiarlo se vuelve a la página 1; **S002-3** paginación, filtro y orden en SQL (`OFFSET/FETCH`) con el total
devuelto junto con la página, objetivo < 3 s por página; **S002-4** la grilla anidada igual que la principal; **S002-5** Q4 S2, 40 h
(solo planeación). Los valores viven en un solo lugar: `backend/config.py` (`PAGE_SIZES`, `DEFAULT_PAGE_SIZE`,
`FILTER_DEBOUNCE_MS`, `FILTER_MIN_CHARS`, `TARGET_SECONDS_PER_PAGE`; interruptor `ENFORCE_FILTER_MIN_CHARS_SERVER`, apagado) y en
las constantes de `front/sandbox/app.js` / `GRID_PAGING_CONFIG` del snippet Angular.

| Capa | Cambio en el sandbox | Cambio a aplicar en el código real | Validación |
| --- | --- | --- | --- |
| **SQL** | `db/sql/07_sp_get_viv_tasas_opex_paginado.sql` (`ADMMPP_PR.SP_GET_VIV_TASAS_OPEX_PAGINADO`, 30 caracteres, sobre `ADMMPP_PR.VW_VIV_TASAS_OPEX`, columnas físicas): SP de ejemplo con `@PAGE,@SIZE,@SORT,@DIR` + filtros, dos resultados (total y página), orden por lista blanca de `CASE` sin SQL dinámico, desempate con el orden de la HU | Cada vista/SP de consulta de grilla (`VW_*`, `SP_GET_*`, incluidos los anidados de `GET_PARAMS_SOURCES`) recibe los mismos parámetros y devuelve total + página. Lo prioritario es la consulta de los parámetros con más filas; el resto se puede migrar por tandas | **ESCRITO, NO EJECUTADO**. Rendimiento < 3 s **no medido** (requiere volumen real) |
| **Backend** (capas MPP, sin capa nueva) | **Repository**: `infrastructure/repositories/parameters_repository.py` (`ParametersRepository`, base común: `get_page(filters, req)` = `COUNT` + `OFFSET/FETCH` parametrizado, `ORDER BY` solo de la lista blanca de columnas con el orden por defecto como desempate, `LIKE` con comodines escapados; `page_in_memory` con el mismo contrato para dobles y pruebas) extendido por `generic_bulk_repository.py` (`GenericBulkRepository.get_all`), `generic_single_table_repository.py` y `generic_crud_parameters_repository.py`; `OpexHomeLoanRepository` extiende `GenericBulkRepository`. **Use Case** existente `get_opex_home_loan_params_use_case.py`: `parse_page_request` (`page`, `size` ∈ {10,30,50}, `sort` en lista blanca, `dir`), `check_text_filter`, `paged` (con `page_sizes`); `get_opex_home_loan_audit_use_case.py` acepta `size`. **Domain**: `domain/entities/page_request.py` (`PageRequest`, objeto de valor). **API**: sin cambios de código (el controlador pasa la consulta tal cual) | En `parameters_repository.py`, `generic_bulk_repository.py`, `generic_single_table_repository.py` y `generic_crud_parameters_repository.py` REALES: añadir `get_page` (o su equivalente) con `OFFSET/FETCH` y el `COUNT` con el mismo filtro; en el caso de uso de consulta REAL: `page,size,sort,dir` más los filtros, devolver `{items,total,page,page_size,...}`; `sort` solo contra la lista de columnas del `serviceType`. La rama anidada de `get-params` aplica lo mismo (S002-4). Los `serviceType` que hoy devuelven la lista completa sin envoltorio deben pasar a devolver el objeto paginado: **cambio de contrato**, el front debe migrar a la vez | Casos de uso, endpoint HTTP y texto SQL generado por el repositorio: **VERIFICADO** (`tests/test_mpp002_paginacion.py`). Repositorio contra SQL Server y `function_app.py`: **NO EJECUTADOS** |
| **Front** | `front/sandbox/`: selector 10/30/50, encabezados ordenables, filtro con `debounce` 300 ms y mínimo 2 caracteres, páginas numeradas al pie, reinicio a la página 1. `front/grid-server-paging.snippet.ts` | `tablesPersonalParameters` y `nested-table` (reemplazar filtro/orden/paginación locales por el estado enviado al servidor con `switchMap`); `personalParameters.service.ts` (parámetros `page,size,sort,dir`); `ParameterTableColumn` (columnas ordenables). Al ser declarativo, **aplica a todos los parámetros a la vez, incluido OPEX Vivienda del piloto** | Snippet: **NO COMPILADO**. Sandbox: `node --check` y flujo por HTTP; **no se abrió en un navegador** |

Compatibilidad con el piloto: la respuesta de `get-params` conserva todos los campos anteriores (`items`, `page`, `page_size`, `total`,
`total_pages`, `ultimo_cargue`) y agrega `page_sizes`, `sort`, `dir`. El tamaño por defecto sigue siendo 10. `OpexHomeLoanRepository.get_all` cambió de
`(filters, page, page_size)` a `(filters, req)` (cambio interno; pruebas actualizadas).

Grilla anidada: el sandbox no tiene un parámetro anidado real (el real es `type_rate_homologation` / `destinations_products`, sin
código aquí). Se verificó que la misma lógica (`ParametersRepository.page_in_memory` / `get_page`) pagina y ordena una lista hija ficticia; el cableado de la rama anidada
de `get-params` y de `nested-table` queda **solo documentado**.

## Preguntas abiertas MPP_002
1. ¿El mínimo de 2 caracteres también debe validarse en el servidor? (hoy solo el front; interruptor listo).
2. ¿Filtros por columna (como el piloto), uno global, o ambos? La HU solo dice "los filtros". Se conservaron los filtros por columna del piloto.
3. ¿Orden por clic en encabezado y de varias columnas a la vez? Se implementó una columna principal con el orden por defecto como desempate.
4. Filtros de columnas numéricas: igualdad exacta (piloto) y sin el mínimo de 2 caracteres. ¿Es lo esperado?
5. ¿Cuál es el volumen real de filas por parámetro y la meta de 3 s se mide con qué datos?
6. Contrato: ¿hay otros consumidores de `get-params` (otros módulos, reportes) que dependan de la lista completa sin paginar?
