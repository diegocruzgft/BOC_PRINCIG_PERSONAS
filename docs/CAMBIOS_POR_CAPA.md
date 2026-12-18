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

## Ola 4 (TO_114, TO_116, TO_117): componentes reutilizados por nombre y cambios a aplicar en los archivos reales
Detalle por HU en `docs/ola4/OLA4_CAMBIOS_POR_CAPA.md`. Los SP reales existentes **no se modifican** en este repositorio; los cambios que necesitarían están como
**PROPUESTA pendiente de aprobación del equipo** en ese documento. El rechazo de duplicados (TO_116) lo hace el SP con su mensaje real (`El archivo contiene códigos comerciales duplicados.`); la validación del rango de fechas (TO_117) está en el **Use Case**, no en el Repository.

| HU | Capa | Archivo real (nombre reutilizado) | Equivalente en el sandbox | Cambio a aplicar en el real |
| --- | --- | --- | --- | --- |
| TO_114 | Domain | `domain/entities/parameters_administration/special_segments.py` | `SpecialSegments`, `SpecialSegmentsCatalogs` | Mantener atributos; añadir los catálogos solo si no existe equivalente |
| TO_114 | Repository | `specialSegments_repository.py` | `SpecialSegmentsRepository` (+ doble en memoria) | `get_all` con orden y filtro por los 5 campos; `get_catalogs`; `replace_all` que llame al SP con borrado total |
| TO_114 | Use Case | `load_special_segments_use_case.py` | `LoadSpecialSegmentsUseCase`, `GetSpecialSegmentsUseCase` | Validar catálogos (S114-3) y rechazar el cargue completo con error por fila |
| TO_114 | SQL | `SP_MERGE_SEGMENTOS_ESPECIALES`, `VW_DETALLES_SEGMENTOS_ESPEC` | `SP_MERGE_TASAS_SEG_ESPECIALES`, `VW_TASAS_SEG_ESPECIALES` | **PROPUESTA** (no aplicada): borrado total en una transacción |
| TO_116 | Domain | `domain/entities/parameters_administration/commercial_plant.py` | `CommercialPlant` | Sin cambio de atributos |
| TO_116 | Repository | `commercial_plant_repository.py` | `CommercialPlantRepository` (+ doble) | Orden por zona comercial ascendente (si no lo hace ya el SP/vista); `merge` llama el SP; **sin** lógica de duplicados |
| TO_116 | Use Case | `load_commercial_plant_use_case.py` | `LoadCommercialPlantUseCase`, `GetCommercialPlantUseCase` | Validar solo la estructura del Excel y devolver el mensaje del SP (duplicado de Código sin mayúsculas ni espacios; rechazo total) |
| TO_116 | SQL | `SP_INSERT_PLANTA_COMERCIAL`, `SP_GET_PLANTA_COMERCIAL` | `SP_MERGE_PLANTA_COMERCIAL`, `VW_PLANTA_COMERCIAL` | **PROPUESTA** opcional (no aplicada): índice único sobre el Código normalizado |
| TO_117 | API / Use Case | endpoint y caso de uso `get-audit` existentes | `get_audit` del controlador, `GetAuditUseCase` | Aceptar `fechaInicio`/`fechaFin`, validar rol, rango (obligatorio, fin >= inicio, 12 meses) y devolver Excel; sin capa nueva |
| TO_117 | Repository | `file_load_control_repository.py` | `FileLoadControlRepository` (+ doble) | `get_audit` con rango de fechas en UTC (el Use Case convierte desde hora de Colombia) |
| TO_114/116 | Repository | `file_load_control_repository.py` | `FileLoadControlRepository.log_load` / `get_last_load` | En el real el control de cargues y la auditoría ya existen: reutilizarlos |
| Común | config | `config.py` | `CONFIG_JSON_SPECIAL_SEGMENTS`, `CONFIG_JSON_COMMERCIAL_PLANT`, `VIEWS_BY_PARAM_TYPE` | Sin cambio de columnas; registrar las vistas si no existen |
| Común | infra | conexión existente | `infrastructure/database.py` | Usar la conexión real y borrar este módulo |

Estándares MPP de nombres SQL aplicados a las tres HU (tablas `TBL_*` en `ADMMPP`; vistas y SP en `ADMMPP_PR`; prefijos de tipo; <= 30): tabla OLD -> NEW por HU en `docs/ola4/OLA4_CAMBIOS_POR_CAPA.md`.
