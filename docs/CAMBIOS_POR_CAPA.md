# Cambios por capa y su validación - HU VIV_018 OPEX Vivienda (sandbox, SF-216)

Estado de cada afirmación: **VERIFICADO** = ejecutado aquí; **ESCRITO, NO EJECUTADO** = revisado a mano, sin entorno para correrlo.

| Capa | Cambio | Validación |
| --- | --- | --- |
| **SQL** (`db/sql/`) | Esquemas `ADMMPP`/`ADMMPP_PR`; tablas de apoyo ficticias `SEGMENTOS`, `LINEAS_CREDITO`, `PRODUCTO_PLAZOS`; `TBL_OPEX_VIVIENDA` (5 columnas + fecha y usuario de cargue, llave de 4 campos, CHECK 0..100 y >= 0, FK a catálogos); `VW_OPEX_VIVIENDA` ordenada; `SP_MERGE_OPEX_VIVIENDA` (JSON vía `OPENJSON`, reemplazo total en una transacción con `XACT_ABORT` y `ROLLBACK`, revalida catálogos, duplicados y rangos); auditoría `TBL_AUDITORIA_OPEX_VIVIENDA` + `SP_AUDITAR_RECHAZO_OPEX_VIVIENDA` (**estructura propuesta, DDL real no encontrado en Kora**) | **ESCRITO, NO EJECUTADO** (sin SQL Server). La lógica equivalente sí está probada en Python |
| **Backend** (`backend/mpp_opex/`) | `CONFIG_JSON_OPEX_VIVIENDA` con `VALID_COLUMNS`; `VIEWS_BY_PARAM_TYPE`; registro del tipo (`registry.py`); caso de uso `load_opex_vivienda_use_case.py` (lógica pura en `domain.py`); puerto `ports.py` con adaptador en memoria y adaptador SQL (pyodbc, import protegido); endpoints `get-params`, `load-params`, `get-audit` en `handlers.py`; envoltorio `function_app.py`; `local_runner.py` | Casos de uso, endpoints y runner HTTP: **VERIFICADO** (34 pruebas `unittest`). Adaptador SQL y `function_app.py`: **ESCRITOS, NO EJECUTADOS** |
| **Front** (`front/`) | Entrada `ParameterDefinition` (`viewType 'table'`, `products ['VIVIENDA']`, `supportsFileUpload`, `readOnly`, `excelColumns`, `sortFields`, `catalogs`) como snippet; pantalla sandbox HTML+JS (grilla 10/página, 4 filtros, último cargue, cargue Excel) | Snippet: **NO COMPILADO** (el archivo real y su tipo no existen aquí). Pantalla: sintaxis JS comprobada con `node --check` y flujo comprobado vía HTTP con el runner; **no se abrió en un navegador** |
| **Pruebas** (`tests/`) | 34 pruebas; 6 Excel ficticios reproducibles; lector/escritor xlsx propios | **VERIFICADO** |

## Reglas de la HU y dónde se cubren
CA1 último cargue: `get_last_load` / `ultimo_cargue`. CA2 duplicado: `domain.validate_file` (mensaje S0) y SP. CA3 10/página y
filtros: `GetParamsUseCase` + repos. CA4 orden: repos y vista. CA5 reemplazo total solo si todo valida: `replace_all` atómico.
CA6 solo lectura: no hay endpoints de edición/borrado. Regla 7 catálogos contra base: `get_catalogs`.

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
(solo planeación). Los valores viven en un solo lugar: `backend/mpp_opex/config.py` (`PAGE_SIZES`, `DEFAULT_PAGE_SIZE`,
`FILTER_DEBOUNCE_MS`, `FILTER_MIN_CHARS`, `TARGET_SECONDS_PER_PAGE`; interruptor `ENFORCE_FILTER_MIN_CHARS_SERVER`, apagado) y en
las constantes de `front/sandbox/app.js` / `GRID_PAGING_CONFIG` del snippet Angular.

| Capa | Cambio en el sandbox | Cambio a aplicar en el código real | Validación |
| --- | --- | --- | --- |
| **SQL** | `db/sql/07_sp_get_opex_vivienda_paginado.sql`: SP de ejemplo con `@PAGE,@SIZE,@SORT,@DIR` + filtros, dos resultados (total y página), orden por lista blanca de `CASE` sin SQL dinámico, desempate con el orden de la HU | Cada vista/SP de consulta de grilla (`VW_*`, `SP_GET_*`, incluidos los anidados de `GET_PARAMS_SOURCES`) recibe los mismos parámetros y devuelve total + página. Lo prioritario es la consulta de los parámetros con más filas; el resto se puede migrar por tandas | **ESCRITO, NO EJECUTADO**. Rendimiento < 3 s **no medido** (requiere volumen real) |
| **Backend** | `paging.py` (común: `parse_page_request` con `page`, `size` ∈ {10,30,50}, `sort` en lista blanca, `dir`; `build_page` con `total`, `total_pages`, `page_sizes`; `paginate_in_memory` y `sql_order_by`). El puerto `query(filters, req)` recibe un `PageRequest`; `GetParamsUseCase` y `GetAuditUseCase` lo usan; adaptador SQL arma `ORDER BY` seguro y `OFFSET/FETCH` | En `get-params` (Azure Function): aceptar `page,size,sort,dir` más los filtros y devolver `{items,total,page,page_size,...}`; el parámetro `sort` solo contra la lista de columnas del `serviceType`. La rama anidada de `get-params` aplica lo mismo (S002-4). Los `serviceType` que hoy devuelven la lista completa sin envoltorio deben pasar a devolver el objeto paginado: **cambio de contrato**, el front debe migrar a la vez | Casos de uso, endpoint HTTP y texto SQL generado por el adaptador: **VERIFICADO** (`tests/test_mpp002_paginacion.py`). Adaptador SQL contra SQL Server y `function_app.py`: **NO EJECUTADOS** |
| **Front** | `front/sandbox/`: selector 10/30/50, encabezados ordenables, filtro con `debounce` 300 ms y mínimo 2 caracteres, páginas numeradas al pie, reinicio a la página 1. `front/grid-server-paging.snippet.ts` | `tablesPersonalParameters` y `nested-table` (reemplazar filtro/orden/paginación locales por el estado enviado al servidor con `switchMap`); `personalParameters.service.ts` (parámetros `page,size,sort,dir`); `ParameterTableColumn` (columnas ordenables). Al ser declarativo, **aplica a todos los parámetros a la vez, incluido OPEX Vivienda del piloto** | Snippet: **NO COMPILADO**. Sandbox: `node --check` y flujo por HTTP; **no se abrió en un navegador** |

Compatibilidad con el piloto: la respuesta de `get-params` conserva todos los campos anteriores (`items`, `page`, `page_size`, `total`,
`total_pages`, `ultimo_cargue`) y agrega `page_sizes`, `sort`, `dir`. El tamaño por defecto sigue siendo 10. El puerto cambió de
`query(filters, page, page_size)` a `query(filters, req)` (cambio interno; pruebas actualizadas).

Grilla anidada: el sandbox no tiene un parámetro anidado real (el real es `type_rate_homologation` / `destinations_products`, sin
código aquí). Se verificó que la misma lógica (`paging`) pagina y ordena una lista hija ficticia; el cableado de la rama anidada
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
| **SQL** | `db/sql/08_vw_porc_depositos_act_ultimo.sql`: tabla de sandbox `TBL_PORC_DEPOSITOS_ACT_SANDBOX` (valor, usuario, fecha UTC, un registro por cargue) y vista `VW_PORC_DEPOSITOS_ACT_ULTIMO` (`TOP (1)` más reciente) | Crear `ADMMPP.VW_PORC_DEPOSITOS_ACT_ULTIMO` sobre `TBL_PORCENTAJE_DEPOSITOS_ACT` con sus columnas reales de fecha, usuario y valor; o extender `SP_GET_PORC_DEPOSITOS_ACT` si ya devuelve esos datos. No se toca el SP/tabla de guardado | **ESCRITO, NO EJECUTADO**. DDL real **no disponible** |
| **Backend** | Tipo `currentDeposists_percentageAv` en `registry.py` (`GetLastDepositsUseCase`, puerto `DepositsRepository`, adaptadores memoria y SQL en `adapters/deposits.py`). `get-params` responde `{"ultimo_cargue": {fecha_hora, usuario, valor}}` o, sin cargues, `ultimo_cargue: null` + mensaje configurable. Se agregó `save-param` y un registro de repositorios por tipo (`build_repositories`) solo para poder guardar y probar en el sandbox | Agregar la vista a `GET_PARAMS_SOURCES`/`VIEWS_BY_PARAM_TYPE` para este `serviceType` y devolver los 3 campos; el guardado existente (`save_entity_param_use_case`) no cambia | Casos de uso, HTTP y texto SQL: **VERIFICADO** (`tests/test_to113_depositos.py`). Adaptador SQL real y `function_app.py`: **NO EJECUTADOS** |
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
| **SQL** | `db/sql/09_vw_items_segmentos_especiales.sql`: tabla ficticia `SEGMENTOS_ESPECIALES` y vista `VW_ITEMS_SEGMENTOS_ESPECIALES` ordenada por Descripción, Id y Descripción | Ajustar `ORDER BY DESCRIPCION ASC` (con desempate por Id) en `VW_ITEMS_SEGMENTOS_ESPECIALES` y en la rama de lectura de `SP_CRUD_SEGMENTOS_ESPECIALES` (la que alimenta grilla y listas). El Id **no se quita de la vista** (lo usan edición y listas) | **ESCRITO, NO EJECUTADO**. DDL real **no disponible** |
| **Backend** | Tipos `special_segments_admin` (grilla: `GetSpecialSegmentsUseCase`, filtro `descripcion`, paginación/orden de MPP_002, `hidden_fields:["id"]`) y `special_segments_catalog` (lista completa ordenada), puerto `SpecialSegmentsRepository`, adaptadores memoria y SQL (`adapters/special_segments.py`) | Si la consulta ya usa la vista, basta el `ORDER BY` de la vista y MPP_002 (filtro `descripcion`, `OFFSET/FETCH`). Verificar que **todas** las listas que consumen la tabla (`VIEWS_BY_PARAM_TYPE_CATALOGS`) usen el mismo orden | Casos de uso, HTTP y texto SQL: **VERIFICADO** (`tests/test_to115_segmento_especial.py`). SQL real y `function_app.py`: **NO EJECUTADOS** |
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
