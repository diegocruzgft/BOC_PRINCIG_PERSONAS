# Cambios por capa y su validación - HU VIV_018 OPEX Vivienda (sandbox, SF-216)

Estado de cada afirmación: **VERIFICADO** = ejecutado aquí; **ESCRITO, NO EJECUTADO** = revisado a mano, sin entorno para correrlo.

| Capa | Cambio | Validación |
| --- | --- | --- |
| **SQL** (`db/sql/`) | Esquemas `ADMMPP`/`ADMMPP_PR`; réplica sandbox del DDL real `TBL_PRODUCTOS`, `TBL_PRODUCTO_PLAZOS` y `TBL_CONF_GRID`, catálogos ficticios `TBL_SEGMENTOS` y `TBL_VIV_LINEAS_CREDITO`; `TBL_VIV_TASAS_OPEX` (id identity, catálogos por ID, `NUM_OPEX_EA` como fracción, `STR_USUARIO_CREACION`/`DTM_FECHA_CREACION`, llave única de 4 campos); `ADMMPP_PR.VW_VIV_TASAS_OPEX` (une catálogos, OPEX en porcentaje, sin TOP); `ADMMPP_PR.SP_MERGE_VIV_TASAS_OPEX` (patrón del SP real: `@items_json`, `@truncate`, salida `ok/message/insertados/actualizados/afectados`, 14 pasos, mensaje de duplicado S0 v2; igual al de la rama de referencia); `06_tbl_conf_grid_viv_opex.sql` (fila `viv_opex` de `TBL_CONF_GRID`); **sin auditoría**: se retiró `TBL_VIV_AUDITORIA_TASAS_OPEX` y `SP_MERGE_VIV_RECHAZ_TASAS_OPEX` (la HU no exige auditar el cargue). `SP_GET_VIV_TASAS_OPEX_PAGINADO` (MPP_002) lee las columnas `DTM_FECHA_CREACION`/`STR_USUARIO_CREACION` de la vista | **ESCRITO, NO EJECUTADO** (sin SQL Server). La lógica equivalente sí está probada en Python |
| **Backend** (`backend/`, capas MPP) | **API**: `api/viv_opex_controller.py` (get-params, load-params y save-param de TO_113; el registro de tipos `LOAD_USE_CASES` apunta a `LoadVivOpexUseCase`; traduce el `AppError` a HTTP) y `api/viv_opex_blueprint.py` registrado en `function_app.py`; **Use Case**: `load_viv_opex_use_case.py` (`LoadVivOpexUseCase`, plantilla de cargue; el SP valida) y `get_viv_opex_params_use_case.py` (`GetVivOpexParamsUseCase` + ayudantes comunes de las grillas); **Repository**: `viv_opex_repository.py` (plantilla), `viv_opex_grid_repository.py` (`VivOpexGridRepository`: hereda de la plantilla y de `ParametersRepository`; agrega `get_all` paginado y `get_last_load`) y su doble en memoria `in_memory_viv_opex_repository.py` + `in_memory_sp_merge_viv_tasas_opex.py`; **Domain**: `VivOpex`, `SpLoadResult`, `PageRequest`; `config.py`; `dependencies.py`; `local_runner.py`. Se retiró la versión anterior (entidad, caso de uso de cargue, repositorio y doble en memoria con nombres `...HomeLoan`, y la auditoría): queda UNA sola versión de VIV_018, la de la plantilla | Casos de uso, endpoints y runner HTTP: **VERIFICADO** (99 pruebas `unittest`, `PYTHONPATH=backend`). Adaptador SQL y `function_app.py`: **ESCRITOS, NO EJECUTADOS** |
| **Front** (`front/`) | Entrada `ParameterDefinition` (`viewType 'table'`, `products ['VIVIENDA']`, `supportsFileUpload`, `readOnly`, `excelColumns`, `sortFields`, `catalogs`) como snippet; pantalla sandbox HTML+JS (grilla 10/página, 4 filtros, último cargue, cargue Excel) | Snippet: **NO COMPILADO** (el archivo real y su tipo no existen aquí). Pantalla: sintaxis JS comprobada con `node --check` y flujo comprobado vía HTTP con el runner; **no se abrió en un navegador** |
| **Pruebas** (`tests/`) | 99 pruebas; 6 Excel ficticios reproducibles; lector/escritor xlsx propios | **VERIFICADO** |

## Reglas de la HU y dónde se cubren
CA1 último cargue: `get_last_load` / `ultimo_cargue`. CA2 duplicado: `validate_file` en el caso de uso de cargue (mensaje S0) y SP. CA3 10/página y
filtros: `GetVivOpexParamsUseCase` + `get_all` del repositorio. CA4 orden: repositorio (la vista ya no ordena). CA5 reemplazo total solo si todo valida: `@truncate = 1` en el SP (transacción).
CA6 solo lectura: no hay endpoints de edición/borrado. Regla 7 catálogos contra base: `get_catalogs` (el repositorio los lee; el caso de uso decide).

## Estándares MPP aplicados (refactor SF-216, rama 181226)
BD: esquema de datos `ADMMPP`, de programas `ADMMPP_PR` (vista y SP); `TBL_<PLURAL>`, módulo `VIV` en las no generales; prefijos `STR_/NUM_/DTM_/BLN_`; todo nombre <= 30 caracteres (`SP_MERGE_VIV_RECHAZ_TASAS_OPEX` = 30, se quitó la vocal final de RECHAZO); vistas sin límite de filas; el patrón de 14 pasos de `SP_MERGE_VIV_FACTOR_AJUSTE_FTP` aplica solo a SP de cargue: `SP_GET_VIV_TASAS_OPEX_PAGINADO` (MPP_002, consulta de grilla), la vista de TO_113 y la de TO_115 (que usa el `SP_CRUD_SEGMENTOS_ESPECIALES` real, sin modificar) quedan fuera, sin marca de «por alinear» (su script real no está disponible). Backend: API -> Use Case -> Repository -> Domain, sin SQL en el caso de uso ni negocio en el repositorio; el contrato HTTP no cambió.

Cambios a aplicar en los archivos reales del banco (no disponibles aquí): registrar el tipo `opex_vivienda` en el despacho de `load_opex_params_use_case.py` (o reutilizar su `execute()` con la nueva clase); si el banco exige auditar el cargue, usar `FileLoadControlRepository` / `TBL_CONFIG_AUDITORIA_PARAMETROS` (en este sandbox no se audita); añadir `VIEWS_BY_PARAM_TYPE["opex_vivienda"] = "ADMMPP_PR.VW_VIV_TASAS_OPEX"`.

## Decisiones NO_DEFINIDO y cómo se manejaron (nada inventado: mínimo de la petición o configurable)
| ID | Tema | Manejo en el sandbox |
| --- | --- | --- |
| D7/D8 | Nombre del tipo y nuevo vs adaptar | Tipo nuevo `opex_vivienda` (recomendación del informe); ver `PUNTO_TECNICO_OPEX_VIVIENDA.md`. Cambiable en `config.PARAM_TYPE` |
| D9/S0 | Mensaje de duplicado | Texto fijo de la petición; **pendiente de validación del negocio**; una sola constante (`DUP_MESSAGE`) |
| D10 | Rango de `Rango_plazo_inferior` y tope de monto | Sin tope más allá de entero >= 0 y del tipo de dato (INT / BIGINT); el plazo debe existir en `PRODUCTO_PLAZOS` del producto |
| D11 | Coherencia de rangos (solape/huecos) | No se valida (solo llave única) |
| D12 | Plazo contra producto/plazos | Se valida contra la tabla para el producto `PRODUCTO_VIVIENDA` (variable de entorno, por defecto `VIVIENDA`) |
| D13 | Formato OPEX_EA y nombres de columna | Se acepta `12.5` y `12.5%` como **12,5 puntos porcentuales** (0.125 = 0,125 %; no se convierten fracciones); coma decimal rechazada; máx. 4 decimales (`OPEX_EA_MAX_DECIMALS`, regla común de Kora); nombres exactos de la HU (`Segmento`, `Línea`, `Rango_plazo_inferior`, `Rango_monto_inferior`, `OPEX_EA`) comparados tras recortar espacios y normalizar Unicode, sensibles a mayúsculas; celda vacía = valor ausente. Segmento/Línea se comparan sin distinguir mayúsculas (como la colación por defecto de SQL Server) y se guarda la escritura del catálogo |
| D14 | Auditoría | **Retirada.** La HU (CA1 a CA6) no exige auditar ni consultar histórico: el último cargue (CA1) sale de la tabla. `LoadVivOpexUseCase` (plantilla) no audita y no hay endpoint get-audit de OPEX. Si el banco la exige, se registra en un `except` que vuelve a lanzar el mismo `AppError`, sin cambiar el orden de la plantilla |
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
| **Backend** (capas MPP, sin capa nueva) | **Repository**: `infrastructure/repositories/parameters_repository.py` (`ParametersRepository`, base común: `get_page(filters, req)` = `COUNT` + `OFFSET/FETCH` parametrizado, `ORDER BY` solo de la lista blanca de columnas con el orden por defecto como desempate, `LIKE` con comodines escapados; `page_in_memory` con el mismo contrato para dobles y pruebas) extendido por `generic_single_table_repository.py`, `generic_crud_parameters_repository.py` y `viv_opex_grid_repository.py` (OPEX Vivienda). **Use Case** existente `get_viv_opex_params_use_case.py`: `parse_page_request` (`page`, `size` ∈ {10,30,50}, `sort` en lista blanca, `dir`), `check_text_filter`, `paged` (con `page_sizes`). **Domain**: `domain/entities/page_request.py` (`PageRequest`, objeto de valor). **API**: sin cambios de código (el controlador pasa la consulta tal cual) | En `parameters_repository.py`, `generic_bulk_repository.py`, `generic_single_table_repository.py` y `generic_crud_parameters_repository.py` REALES: añadir `get_page` (o su equivalente) con `OFFSET/FETCH` y el `COUNT` con el mismo filtro; en el caso de uso de consulta REAL: `page,size,sort,dir` más los filtros, devolver `{items,total,page,page_size,...}`; `sort` solo contra la lista de columnas del `serviceType`. La rama anidada de `get-params` aplica lo mismo (S002-4). Los `serviceType` que hoy devuelven la lista completa sin envoltorio deben pasar a devolver el objeto paginado: **cambio de contrato**, el front debe migrar a la vez | Casos de uso, endpoint HTTP y texto SQL generado por el repositorio: **VERIFICADO** (`tests/test_mpp002_paginacion.py`). Repositorio contra SQL Server y `function_app.py`: **NO EJECUTADOS** |
| **Front** | `front/sandbox/`: selector 10/30/50, encabezados ordenables, filtro con `debounce` 300 ms y mínimo 2 caracteres, páginas numeradas al pie, reinicio a la página 1. `front/grid-server-paging.snippet.ts` | `tablesPersonalParameters` y `nested-table` (reemplazar filtro/orden/paginación locales por el estado enviado al servidor con `switchMap`); `personalParameters.service.ts` (parámetros `page,size,sort,dir`); `ParameterTableColumn` (columnas ordenables). Al ser declarativo, **aplica a todos los parámetros a la vez, incluido OPEX Vivienda del piloto** | Snippet: **NO COMPILADO**. Sandbox: `node --check` y flujo por HTTP; **no se abrió en un navegador** |

Compatibilidad con el piloto: la respuesta de `get-params` conserva todos los campos anteriores (`items`, `page`, `page_size`, `total`,
`total_pages`, `ultimo_cargue`) y agrega `page_sizes`, `sort`, `dir`. El tamaño por defecto sigue siendo 10. `VivOpexGridRepository.get_all` cambió de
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

---

# HU TO_113 % disponibilidad de depósitos actuales (Ola 1, SF-216) - vista del último cargue

Parámetro existente de valor único (`currentDeposists_percentageAv`, `viewType 'single-form'`, Libre Inversión). La HU: crear una vista del
último cargue con **fecha, usuario y último valor guardado**; sin criterios de orden; **el funcionamiento y las validaciones actuales no cambian**.

| Capa | Cambio en el sandbox | Cambio a aplicar en el código real | Validación |
| --- | --- | --- | --- |
| **SQL** | `db/sql/08_vw_porc_depositos_act.sql`: tabla de sandbox `ADMMPP.TBL_PORC_DEPOSITOS_ACT_SANDBOX` (columnas `NUM_ID_CARGUE`, `NUM_VALOR`, `STR_USUARIO_CARGUE`, `DTM_FECHA_CARGUE`, un registro por cargue; 30 caracteres) y vista `ADMMPP_PR.VW_PORC_DEPOSITOS_ACT` (sin `TOP`: el último cargue es `ORDER BY NUM_ID_CARGUE DESC OFFSET 0 ROWS FETCH NEXT 1 ROWS ONLY` del repositorio) | Crear `ADMMPP_PR.VW_PORC_DEPOSITOS_ACT` sobre `TBL_PORCENTAJE_DEPOSITOS_ACT` con sus columnas reales de fecha, usuario y valor; o extender `SP_GET_PORC_DEPOSITOS_ACT` si ya devuelve esos datos. No se toca el SP/tabla de guardado | **ESCRITO, NO EJECUTADO**. DDL real **no disponible** |
| **Backend** (capas MPP) | **Domain**: `domain/entities/currentDepositsPercentageAv.py` (`CurrentDepositsPercentageAv`: `valor`, `usuario_cargue`, `fecha_cargue`, `id`; nombre y archivo del dominio real). **Repository**: sin clase nueva: `GenericSingleTableRepository` (`get_last`, `save`; paginación MPP_002 heredada) configurado en `dependencies.py` con la entidad y `config.DEPOSITS_COLUMNS`; doble `in_memory_generic_single_table_repository.py`. **Use Case**: `get_current_deposits_percentage_av_use_case.py` y `save_current_deposits_percentage_av_use_case.py` (regla sustituta 0..100, sin SQL). **API**: tipo `currentDeposists_percentageAv` en `api/viv_opex_controller.py` (`GET_USE_CASES`, `SAVE_USE_CASES`, `save_param`) y `save-param` en el blueprint. `get-params` responde `{"ultimo_cargue": {fecha_hora, usuario, valor}}` o, sin cargues, `ultimo_cargue: null` + mensaje configurable. `save-param` y el registro de repositorios por tipo (`build_repositories`) existen solo para guardar y probar en el sandbox | En el `generic_single_table_repository.py` real: `get_last` (si no existe); agregar la vista a `GET_PARAMS_SOURCES`/`VIEWS_BY_PARAM_TYPE` para este `serviceType` y devolver los 3 campos con la entidad real `currentDepositsPercentageAv.py` (completar atributos); el guardado existente (`save_entity_param_use_case`) no cambia | Casos de uso, HTTP y texto SQL: **VERIFICADO** (`tests/test_to113_depositos.py`). Repositorio contra SQL Server y `function_app.py`: **NO EJECUTADOS** |
| **Front** | Pestaña del sandbox con la vista (fecha, usuario, último valor) y el mensaje cuando no hay cargues; guardado de prueba | En la entrada `currentDeposists_percentageAv` (`single-form`) mostrar un bloque de solo lectura con los 3 campos devueltos por `get-params`, sin `sortFields` ni paginación; el formulario y sus validaciones no cambian | Sandbox: `node --check` y flujo HTTP; **no se abrió en un navegador**. Angular real: **no compilado** |

## Decisiones y supuestos TO_113
- **Qué se muestra si no hay cargues (la petición pide definirlo):** no se inventa ningún valor; `ultimo_cargue` es `null`, se muestra el
  texto `config.DEPOSITS_NO_LOADS_MESSAGE` («Aun no hay cargues registrados para este parametro») y se ocultan fecha, usuario y valor.
  **Por confirmar con el negocio** (texto y si se prefiere otra presentación). Una sola constante.
- Fecha y hora en UTC, formato `AAAA-MM-DDThh:mm:ssZ` (misma convención D15 del piloto); si el negocio quiere hora de Colombia se ajusta en el front o en la vista.
- El valor se muestra como llega (sin redondeo adicional); formato decimal con punto.
- **Sustituto del sandbox:** como las validaciones reales no se conocen, el guardado de prueba aplica la regla común de porcentaje
  0..100 con 4 decimales (interruptor `DEPOSITS_VALIDATE_RANGE`, 0 la apaga). No es parte de la HU: en el real no se toca.
- «Último cargue» = el registro más reciente por fecha/identificador. Si la tabla real no conserva historial (guarda un único valor y lo
  sobrescribe), la vista devuelve ese valor y su fecha de actualización.

## Preguntas abiertas TO_113
1. ¿`TBL_PORCENTAJE_DEPOSITOS_ACT` guarda historial o sobrescribe? ¿Qué columnas de fecha y usuario tiene? (hay que verlo con el banco).
2. ¿Qué se muestra si no hay cargues? (propuesta: mensaje informativo, ver arriba).
3. ¿Zona horaria de la fecha (UTC o Colombia)?
4. ¿La vista debe mostrarse junto al formulario o en una pantalla aparte? ¿El usuario es el login o el nombre completo?

---

# HU TO_115 Segmento especial, tabla administrable (Ola 1, SF-216) - ajuste de configuración

Tabla administrable existente (`administration/config`; backend `SP_CRUD_SEGMENTOS_ESPECIALES` y `VW_ITEMS_SEGMENTOS_ESPECIALES`). Criterios:
(1) quitar de la grilla «Id Segmento Especial»; (2) ordenar la grilla y las listas por **Descripción** alfabético ascendente; (3) filtro por
Descripción que filtra la grilla mientras se escribe. El CRUD existente no cambia y no se reconstruyó.

| Capa | Cambio en el sandbox | Cambio a aplicar en el código real | Validación |
| --- | --- | --- | --- |
| **SQL** | `db/sql/09_vw_items_segmentos_especiales.sql`: tabla ficticia `ADMMPP.TBL_SEGMENTOS_ESPECIALES` (`NUM_ID_SEGMENTO_ESPECIAL`, `STR_DESCRIPCION`) y vista `ADMMPP_PR.VW_ITEMS_SEGMENTOS_ESPECIALES` (nombre real de la HU; sin `TOP` ni `ORDER BY`: el orden por Descripción lo aplica el repositorio) | En la vista real `VW_ITEMS_SEGMENTOS_ESPECIALES` quitar el límite de filas si lo tiene y dejar que la consulta paginada ordene por Descripción ASC con desempate por Id; ajustar igual la rama de lectura de `SP_CRUD_SEGMENTOS_ESPECIALES` (la que alimenta grilla y listas). El Id **no se quita de la vista** (lo usan edición y listas) | **ESCRITO, NO EJECUTADO**. DDL real **no disponible** |
| **Backend** (capas MPP) | Es **configuración**, sin repositorio nuevo: `GenericCrudParametersRepository` (consulta paginada MPP_002 `get_page` y lista completa `get_list`) configurado en `dependencies.py` con la entidad `SpecialSegment` (`domain/entities/parameters_administration/special_segment.py`) y `config.SPECIAL_SEGMENTS_*` (columnas físicas, orden `descripcion, id`, `HIDDEN_GRID_FIELDS`); doble `in_memory_generic_crud_parameters_repository.py`. **Use Case**: `get_special_segments_params_use_case.py` (`GetSpecialSegmentsParamsUseCase`: filtro `descripcion`, `parse_page_request`/`paged` del caso de uso de consulta existente, `hidden_fields:["id"]`; `GetSpecialSegmentsCatalogUseCase`: lista completa ordenada). **API**: tipos `special_segments_admin` y `special_segments_catalog` registrados en `GET_USE_CASES` | Si la consulta real ya usa la vista y el repositorio genérico, basta la configuración del tipo (columna oculta `id`, orden por defecto `descripcion`, campo filtrable `descripcion`) y MPP_002 (`OFFSET/FETCH`). Verificar que **todas** las listas que consumen la tabla (`VIEWS_BY_PARAM_TYPE_CATALOGS`) usen el mismo orden. El CRUD (`SP_CRUD_SEGMENTOS_ESPECIALES`) no se toca | Casos de uso, HTTP y texto SQL: **VERIFICADO** (`tests/test_to115_segmento_especial.py`). SQL real y `function_app.py`: **NO EJECUTADOS** |
| **Front** | Pestaña del sandbox: solo la columna Descripción (el Id no se dibuja), filtro con 300 ms / 2 caracteres, tamaño de página, orden ▲/▼ | `front/parameter-definitions.ola1.snippet.ts`: en la entrada de «Segmento especial» quitar `id` de `columns`, `sortFields: [{descripcion, asc}]`, columna filtrable; los selects que usan la tabla toman la lista ya ordenada | Sandbox: `node --check` y flujo HTTP; **no se abrió en un navegador**. Angular real: **no compilado** |

## Decisiones y supuestos TO_115
- «Filtro sensible a la escritura» se interpretó como **filtro que reacciona mientras se escribe** (no como distinción de mayúsculas): texto
  «contiene», **sin distinguir mayúsculas**, con el comportamiento común de MPP_002 (300 ms y desde 2 caracteres, S002-2). **Por confirmar.**
- Alfabético = sin distinguir mayúsculas ni tildes en el sandbox (aproxima una colación española); en el real manda la colación de la base. **Por confirmar.**
- Los nombres de `serviceType` (`special_segments_admin`, `special_segments_catalog`) son propuestos; los reales no están en Kora.
- Se asume que la tabla solo tiene Id y Descripción en la grilla (la HU solo nombra esos dos campos); si hay más columnas, no cambian.
- El «orden en listas» se implementó como una lista completa sin paginar (`special_segments_catalog`).

## Preguntas abiertas TO_115
1. ¿«Sensible a la escritura» = filtrar al teclear (supuesto) o distinguir mayúsculas/minúsculas?
2. ¿Qué otras pantallas o listas consumen esta tabla y deben quedar ordenadas por Descripción? (se identifican con el código real)
3. ¿La colación real ordena tildes y mayúsculas como se espera (por ejemplo «Álamo» junto a «Alamo»)?
4. ¿Hay más columnas en la grilla además del Id y la Descripción?
