# Cambios por capa y su validación - HU VIV_018 OPEX Vivienda (sandbox, SF-216)

Estado de cada afirmación: **VERIFICADO** = ejecutado aquí; **ESCRITO, NO EJECUTADO** = revisado a mano, sin entorno para correrlo.

| Capa | Cambio | Validación |
| --- | --- | --- |
| **SQL** (`db/sql/`) | Esquemas `ADMMPP`/`ADMMPP_PR`; réplica sandbox de `TBL_PRODUCTOS`/`TBL_PRODUCTO_PLAZOS`/`TBL_CONF_GRID` y catálogos ficticios `TBL_SEGMENTOS`, `TBL_VIV_LINEAS_CREDITO`; `TBL_VIV_TASAS_OPEX` (id identity, catálogos por ID, fracción decimal, llave única de 4 campos); `ADMMPP_PR.VW_VIV_TASAS_OPEX`; `ADMMPP_PR.SP_MERGE_VIV_TASAS_OPEX` alineado al SP real (`@items_json`, `@truncate`, 14 pasos, salida ok/message); fila `viv_opex` de `TBL_CONF_GRID` (`26_conf_grid_viv_opex.sql`). Se retiraron la auditoría de OPEX y el SP de rechazo: la HU no exige auditar | **ESCRITO, NO EJECUTADO** (sin SQL Server). La lógica está reproducida en el doble en memoria del SP |
| **Backend** (`backend/`, capas MPP) | **API**: `api/viv_opex_controller.py` (get-params y load-params de OPEX; el registro de tipos `LOAD_USE_CASES` apunta a `LoadVivOpexUseCase` y traduce su `AppError` a HTTP; despacha también RP Actual) y `api/viv_opex_blueprint.py`; **Use Case**: `load_viv_opex_use_case.py` (plantilla) y `get_viv_opex_params_use_case.py`; **Repository**: `viv_opex_repository.py` (plantilla), `viv_opex_grid_repository.py` (agrega `get_all` y `get_last_load`), doble en memoria `in_memory_viv_opex_repository.py` + `in_memory_sp_merge_viv_tasas_opex.py`; **Domain**: `VivOpex`, `SpLoadResult`. Helpers comunes de RP Actual en `home_loan_param_helpers.py`. Se retiró la versión anterior de VIV_018 (entidad, caso de uso, repositorio y doble con nombres `...HomeLoan`, auditoría y get-audit de OPEX): queda UNA sola versión | Casos de uso, endpoints y runner HTTP: **VERIFICADO** (`unittest`, `PYTHONPATH=backend`). Adaptador SQL y `function_app.py`: **ESCRITOS, NO EJECUTADOS** |
| **Front** (`front/`) | Entrada `ParameterDefinition` (`viewType 'table'`, `products ['VIVIENDA']`, `supportsFileUpload`, `readOnly`, `excelColumns`, `sortFields`, `catalogs`) como snippet; pantalla sandbox HTML+JS (grilla 10/página, 4 filtros, último cargue, cargue Excel) | Snippet: **NO COMPILADO** (el archivo real y su tipo no existen aquí). Pantalla: sintaxis JS comprobada con `node --check` y flujo comprobado vía HTTP con el runner; **no se abrió en un navegador** |
| **Pruebas** (`tests/`) | 34 pruebas; 6 Excel ficticios reproducibles; lector/escritor xlsx propios | **VERIFICADO** |

## Reglas de la HU y dónde se cubren
CA1 último cargue: `get_last_load` / `ultimo_cargue`. CA2 duplicado: SP (mensaje S0 v2). CA3 10/página y
filtros: `GetVivOpexParamsUseCase` + `get_all` del repositorio. CA4 orden: repositorio (la vista ya no ordena). CA5 reemplazo total solo si todo valida: `@truncate = 1` en el SP (transacción).
CA6 solo lectura: no hay endpoints de edición/borrado. Regla 7 catálogos contra base: pasos 6 a 9 del SP.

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
| D14 | Auditoría | **Retirada para OPEX.** La HU (CA1 a CA6) no exige auditar ni consultar histórico: el último cargue (CA1) sale de la tabla. `LoadVivOpexUseCase` no audita y no hay get-audit de OPEX. Si el banco la exige, se registra en un `except` que vuelve a lanzar el mismo `AppError` |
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
