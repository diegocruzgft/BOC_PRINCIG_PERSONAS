# Cambios por capa y su validación - HU VIV_020 RP Actual Vivienda (sandbox, SF-216, Ola 5, estándares MPP)

Estado: **VERIFICADO** = ejecutado aquí; **ESCRITO, NO EJECUTADO** = revisado a mano, sin entorno para correrlo.
El código real del banco no está en el repositorio: esto es código propio del sandbox. La columna «Cambio real equivalente»
dice qué se aplicaría en cada archivo real (nombres reales según Kora; el contenido real **no** se pudo ver).

## Decisión de reutilización (regla del piloto)
Los componentes reales `domain/entities/current_weighted_profitability.py` y `infrastructure/repositories/currentWeightedProfitability_repository.py`
(parámetro `cwp` de Libre Inversión: mismas columnas **sin** Línea) **no se reutilizan ni se extienden aquí**: Vivienda tiene otra tabla
(`TBL_VIV_*`), otra llave (5 campos con Línea frente a 4) y un reemplazo total sobre la tabla de LI borraría sus filas. Se crea entidad,
repositorio y casos de uso propios con el tema real + `HomeLoan`: `CurrentWeightedProfitabilityHomeLoan`,
`CurrentWeightedProfitabilityHomeLoanRepository`, `Load/Get...ParamsUseCase`, `Get...AuditUseCase`. Se reutilizan por nombre el patrón de capas, el
tema `TASAS_RENTAB_POND_ACT`, `VIEWS_BY_PARAM_TYPE`, y del piloto (VIV_018) `LoadResult`, `err`, `norm`, `iso`, `paged`, `parse_page`,
`InvalidRequest`/`RepositoryError`, la conexión y `_like` del repositorio OPEX, `xlsx_reader`, el controlador y el blueprint (se registra el tipo
`rp_actual_vivienda` en sus tablas de despacho; los 3 endpoints y el contrato HTTP no cambian). Si el banco decide extender `cwp` con `Línea` y producto,
los cambios a hacer en los archivos reales son: añadir `linea` (y su columna) a la entidad y al `_COLUMNS` del repositorio, y mover las validaciones S020-2/S020-3 al
`load_current_weighted_profitability_params_use_case.py` real.

## Nombres SQL (estándar MPP, todos <= 30)
Tabla `ADMMPP.TBL_VIV_TASAS_RENTAB_POND_ACT` (29), vista `ADMMPP_PR.VW_VIV_TASAS_RENTAB_POND_ACT` (28, sin TOP), SP `ADMMPP_PR.SP_MERGE_VIV_TASAS_RNTB_PND_CT` (30, vocales
quitadas de derecha a izquierda) y auditoría `ADMMPP.TBL_VIV_AUD_TASAS_RNTB_PND_CT` (29). El SP de rechazo `SP_MERGE_VIV_RECHAZ_TRPA` **se retiró**: el SP real de cargue no audita; el repositorio escribe la fila de auditoría (EXITOSO/RECHAZADO) con el `ok`/`message` del SP.
Catálogos generales `TBL_CLUSTERS` y `TBL_RANGOS_CLUSTER` (sandbox; DDL real desconocido). Constraints con la sigla TRPA (`PK_VIV_TRPA`, `UQ_VIV_TRPA`, `FK_VIV_TRPA_*`, `PK_VIV_AUD_TRPA`, `CK_VIV_AUD_TRPA_RES`).

## Alineación al SP real de cargue (`SP_MERGE_VIV_FACTOR_AJUSTE_FTP`, patrón de 14 pasos)
Firma `@items_json NVARCHAR(MAX), @truncate BIT = 0`; `SET NOCOUNT ON`, `SET XACT_ABORT ON`; salida de una fila `ok, message, insertados, actualizados, afectados`; las validaciones hacen `SELECT` + `RETURN` (sin `THROW`);
los 14 pasos en orden. JSON en PascalCase: `Segmento, Linea, RangoInferiorRpActual, Cluster, RangoCluster, PisoRpActual, TechoRpActual, PondPortafolioActual, PondPortafolioNuevo, UserName, ProcessedDate`.
Los 5 campos numéricos son porcentajes: se quita `%`, la coma pasa a punto y se divide entre 100 (se guardan como fracción `decimal(9,6)`; el rango inferior `decimal(16,6)`); la vista devuelve puntos porcentuales y la API no cambia.
La Línea se guarda en `NUM_ID_PRODUCTOS_TIPO_CREDITO` (nombre real en VIV_015/016) y los catálogos por ID (`NUM_ID_SEGMENTO`, `NUM_ID_CLUSTER`, `NUM_ID_RANGO_CLUSTER`); usuario/fecha como `STR_USUARIO_CREACION`/`DTM_FECHA_CREACION`.
Paso 5 cubre S020-5 y los decimales (constantes en el SP; **ya no hay banderas `rango_inferior_*` ni `decimales`**); pasos 7 y 8 listas de no encontrados (segmentos y líneas; clústeres y rangos de clúster); **paso 9 (plazo por producto) no aplica** (la HU no tiene producto ni plazo);
pasos 10 y 11 duplicados con el mensaje **S0 v2** `El registro que intenta cargar ya existe para la llave Segmento=<seg>, Línea=<línea>, Rango inferior RP actual=<n>, Clúster=<c>, Rango clúster=<rc>` (CONCAT sobre el primer duplicado; mismo texto en archivo y contra la tabla; el paso 11 solo con `@truncate = 0`); el cargue de la HU llama con `@truncate = 1` (reemplazo total, `TRUNCATE` solo tras validar).
Fuera del SP y en el caso de uso (conmutables): escala S020-2, ponderación S020-3 y Piso <= Techo S020-6, porque el SP real no las cubre y deben poder apagarse sin cambiar la base; estructura del Excel (columnas faltantes/duplicadas, archivo vacío).

| Capa | Archivo del sandbox | Cambio real equivalente | Validación |
| --- | --- | --- | --- |
| **SQL** | `db/sql/20_tablas_apoyo_cluster.sql` | Catálogos propios del sandbox (nombres y DDL reales no conocidos). Reutilizar las tablas administrables reales Clúster (TO_098) y Rango Clúster (TO_099); no se crean | **NO EJECUTADO** |
| | `21_tbl_viv_tasas_rentab_pond_act.sql` | Tabla nueva `ADMMPP.TBL_VIV_*` (o añadir la línea a `TBL_TASAS_RENTAB_POND_ACT` si el banco decide extender): id identity, catálogos por ID, porcentajes en fracción, llave única de 5 campos; **sin CHECK de negocio** | **NO EJECUTADO** |
| | `22_vw_viv_tasas_rentab_pond_act.sql` | Vista de la grilla sin TOP ni ORDER BY (equivale a `VW_TASAS_RENTAB_POND_ACT`) | **NO EJECUTADO** |
| | `23_tbl_viv_aud_tasas_rntb_pnd_ct.sql` | Usar `TBL_CONFIG_AUDITORIA_PARAMETROS` real y el control de cargues (la fila la escribe el repositorio) | **NO EJECUTADO** |
| | `24_sp_merge_viv_tasas_rntb_pnd_ct.sql` | SP de cargue alineado al patrón real de 14 pasos (ver arriba): valida JSON, obligatorios y tipos, rangos, catálogos y duplicados S0 v2; reemplazo total con `@truncate = 1` | **NO EJECUTADO** (sin SQL Server); solo guarda de texto en `tests/test_sp_contract_rp_actual.py` |
| **Backend** | `backend/config.py` | `CONFIG_JSON_<TIPO>` con `VALID_COLUMNS` (9) + `VIEWS_BY_PARAM_TYPE`; `cwp_flags()` con las validaciones por confirmar que no cubre el SP (S020-2, S020-3, S020-6) | **VERIFICADO** |
| | `application/use_cases/load_current_weighted_profitability_home_loan_params_use_case.py` | Caso de uso de cargue: SOLO estructura del Excel y las reglas por confirmar que el SP no cubre (escala S020-2, ponderación S020-3, Piso<=Techo S020-6); rangos, catálogos y duplicados los valida el SP y no se repiten aquí. Arma `@items_json` y llama `repo.merge(..., truncate=True)` | **VERIFICADO** |
| | `get_current_weighted_profitability_home_loan_params_use_case.py`, `..._audit_use_case.py` | Consulta de la grilla y de la auditoría (solo lectura) | **VERIFICADO** |
| | `infrastructure/repositories/current_weighted_profitability_home_loan_repository.py` | Capa de datos (pyodbc): `merge` ejecuta el SP con `@items_json` y `@truncate`, interpreta `ok`/`message` y audita app-side; SQL parametrizado y mapeo explícito `_COLUMNS` (vista); devuelve entidades | **NO EJECUTADO** |
| | `in_memory_current_weighted_profitability_home_loan_repository.py`, `in_memory_sp_merge_viv_tasas_rntb_pnd_ct.py`, `domain/entities/.../sp_load_result.py` | Solo sandbox (doble de pruebas del repositorio y réplica a mano de los 14 pasos del SP con los mismos mensajes); `SpLoadResult` = contrato de salida del SP | **VERIFICADO** (el doble; el SP real no) |
| | `domain/entities/parameters_home_loan/current_weighted_profitability_home_loan(.py/_audit.py)` | Entidades (`@dataclass`) | **VERIFICADO** |
| | `api/opex_home_loan_controller.py`, `dependencies.py`, `local_runner.py`, `function_app.py` | Registrar el tipo en el registro de tipos (`VIEWS_BY_PARAM_TYPE`); un repositorio por tipo (`build_repositories`), compatible con el piloto | Controlador y runner **VERIFICADO**; `function_app.py` **NO EJECUTADO** |
| **Front** | `front/parameter-definitions.rp-actual-vivienda.snippet.ts` | Entrada `ParameterDefinition` (9 columnas, 4 filtros, 3 catálogos, `readOnly`, `supportsFileUpload`) | **NO COMPILADO** |
| | `front/sandbox/rp_actual.html` + `rp_actual.js` | Solo sandbox | Sintaxis JS con `node --check`; flujo por HTTP verificado; **no se abrió en un navegador** |
| **Pruebas** | `tests/test_current_weighted_profitability_home_loan.py`, `tests/test_sp_contract_rp_actual.py`, `tests/fixtures/generate_fixtures_rp_actual.py` + 8 Excel | Equivalente a las pruebas del módulo real | **VERIFICADO** |

## Reglas de la HU y dónde se cubren
CA1 último cargue: `get_last_load`. CA2 duplicado (S0 v2 con 5 campos): pasos 10 y 11 del SP y `UQ_VIV_TRPA`. CA3 10/página y filtros Segmento, Línea, Clúster,
Rango_cluster: `GetCurrentWeightedProfitabilityHomeLoanParamsUseCase`. CA4 orden: repositorio. CA5 reemplazo total: `merge(..., truncate=True)` (`TRUNCATE` en el SP tras validar). CA6 solo Excel, estructura, columnas
adicionales ignoradas: sin endpoints de edición; `read_items`. CA7 escala: `check_escala`. Ponderación y Piso<=Techo: `check_business_rules`. Rangos S020-5: paso 5 del SP.

## Cambios propuestos a archivos reales (no aplicados)
Ninguno a SP reales. Registrar `rp_actual_vivienda` en el despacho de tipos y `VIEWS_BY_PARAM_TYPE["rp_actual_vivienda"] = "ADMMPP_PR.VW_VIV_TASAS_RENTAB_POND_ACT"`; cambiar la auditoría propuesta por `FileLoadControlRepository`.

## Lo que NO se pudo validar sin el banco
DDL real de `TBL/VW/SP_MERGE_TASAS_RENTAB_POND_ACT` y `CONFIG_JSON_CWP` (S020-4 se tomó de Kora, no del código) y si sirven para Vivienda; el código real de `current_weighted_profitability.py` y de su repositorio;
el script completo de `SP_MERGE_VIV_FACTOR_AJUSTE_FTP` (solo se sigue el patrón documentado); la ejecución del SP nuevo en SQL Server (sintaxis, `OPENJSON`, `STRING_AGG`, `FORMAT`, `TRY_CONVERT` de decimales, colación, `TRUNCATE`); DDL real de Clúster, Rango Clúster, Líneas y auditoría; ejecución en SQL Server (sintaxis, `OPENJSON`, colación, rendimiento); runtime de Azure Functions;
compilación Angular; autenticación/roles; archivos > 20.000 filas; pipeline; los 3 puntos por confirmar con el negocio.
