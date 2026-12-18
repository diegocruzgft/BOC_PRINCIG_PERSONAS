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
tema `TASAS_RENTAB_POND_ACT`, `VIEWS_BY_PARAM_TYPE`, y del piloto (VIV_018) `DUP_MESSAGE`, `LoadResult`, `err`, `norm`, `iso`, `paged`, `parse_page`,
`InvalidRequest`/`RepositoryError`, la conexión y `_like` del repositorio OPEX, `xlsx_reader`, el controlador y el blueprint (se registra el tipo
`rp_actual_vivienda` en sus tablas de despacho; los 3 endpoints y el contrato HTTP no cambian). Si el banco decide extender `cwp` con `Línea` y producto,
los cambios a hacer en los archivos reales son: añadir `linea` (y su columna) a la entidad y al `_COLUMNS` del repositorio, y mover las validaciones S020-2/S020-3 al
`load_current_weighted_profitability_params_use_case.py` real.

## Nombres SQL (estándar MPP, todos <= 30)
Tabla `ADMMPP.TBL_VIV_TASAS_RENTAB_POND_ACT` (29), vista `ADMMPP_PR.VW_VIV_TASAS_RENTAB_POND_ACT` (28, sin TOP), SP `ADMMPP_PR.SP_MERGE_VIV_TASAS_RNTB_PND_CT` (30, vocales
quitadas de derecha a izquierda), auditoría `ADMMPP.TBL_VIV_AUD_TASAS_RNTB_PND_CT` (29) y `ADMMPP_PR.SP_MERGE_VIV_RECHAZ_TRPA` (24; con la regla de vocales no baja de 32, se usa la sigla TRPA).
Catálogos generales `TBL_CLUSTERS` y `TBL_RANGOS_CLUSTER`. Constraints con la sigla TRPA (`PK_VIV_TRPA`, `FK_VIV_TRPA_*`, `PK_VIV_AUD_TRPA`, `CK_VIV_AUD_TRPA_RES`).

| Capa | Archivo del sandbox | Cambio real equivalente | Validación |
| --- | --- | --- | --- |
| **SQL** | `db/sql/20_tablas_apoyo_cluster.sql` | Reutilizar las tablas administrables reales Clúster (TO_098) y Rango Clúster (TO_099); no se crean | **NO EJECUTADO** |
| | `21_tbl_viv_tasas_rentab_pond_act.sql` | Tabla nueva `ADMMPP.TBL_VIV_*` (o añadir `STR_LINEA` a `TBL_TASAS_RENTAB_POND_ACT` si el banco decide extender): llave de 5 campos, 4 decimales; **sin CHECK de negocio** (rango/Piso/Techo son conmutables en el caso de uso) | **NO EJECUTADO** |
| | `22_vw_viv_tasas_rentab_pond_act.sql` | Vista de la grilla sin TOP ni ORDER BY (equivale a `VW_TASAS_RENTAB_POND_ACT`) | **NO EJECUTADO** |
| | `23_tbl_viv_aud_tasas_rntb_pnd_ct.sql`, `25_sp_merge_viv_rechaz_trpa.sql` | Usar `TBL_CONFIG_AUDITORIA_PARAMETROS` real y el control de cargues | **NO EJECUTADO** |
| | `24_sp_merge_viv_tasas_rntb_pnd_ct.sql` | Por alinear con `SP_MERGE_VIV_FACTOR_AJUSTE_FTP`. Solo persiste: reemplazo total en una transacción; **ya no valida** escala, ponderación, rango ni catálogos (eso es del caso de uso); la PK y las FK de la tabla dan la integridad | **NO EJECUTADO** (sin SQL Server) |
| **Backend** | `backend/config.py` | `CONFIG_JSON_<TIPO>` con `VALID_COLUMNS` (9) + `VIEWS_BY_PARAM_TYPE`; `cwp_flags()` con las validaciones por confirmar | **VERIFICADO** |
| | `application/use_cases/load_current_weighted_profitability_home_loan_params_use_case.py` | Caso de uso de cargue real: TODAS las reglas de negocio (estructura, rangos, duplicado S0, escala S020-2, ponderación S020-3, S020-5/S020-6 conmutables) | **VERIFICADO** |
| | `get_current_weighted_profitability_home_loan_params_use_case.py`, `..._audit_use_case.py` | Consulta de la grilla y de la auditoría (solo lectura) | **VERIFICADO** |
| | `infrastructure/repositories/current_weighted_profitability_home_loan_repository.py` | Capa de datos (pyodbc): solo SQL parametrizado y mapeo explícito `_COLUMNS`; devuelve entidades | **NO EJECUTADO** |
| | `in_memory_current_weighted_profitability_home_loan_repository.py` | Solo sandbox (doble de pruebas) | **VERIFICADO** |
| | `domain/entities/parameters_home_loan/current_weighted_profitability_home_loan(.py/_audit.py)`, `home_loan_catalogs.py` | Entidades (`@dataclass`) | **VERIFICADO** |
| | `api/opex_home_loan_controller.py`, `dependencies.py`, `local_runner.py`, `function_app.py` | Registrar el tipo en el registro de tipos (`VIEWS_BY_PARAM_TYPE`); un repositorio por tipo (`build_repositories`), compatible con el piloto | Controlador y runner **VERIFICADO**; `function_app.py` **NO EJECUTADO** |
| **Front** | `front/parameter-definitions.rp-actual-vivienda.snippet.ts` | Entrada `ParameterDefinition` (9 columnas, 4 filtros, 3 catálogos, `readOnly`, `supportsFileUpload`) | **NO COMPILADO** |
| | `front/sandbox/rp_actual.html` + `rp_actual.js` | Solo sandbox | Sintaxis JS con `node --check`; flujo por HTTP verificado; **no se abrió en un navegador** |
| **Pruebas** | `tests/test_current_weighted_profitability_home_loan.py` (39), `tests/fixtures/generate_fixtures_rp_actual.py` + 8 Excel | Equivalente a las pruebas del módulo real | **VERIFICADO** |

## Reglas de la HU y dónde se cubren
CA1 último cargue: `get_last_load`. CA2 duplicado (S0 con 5 campos): `validate_file` (caso de uso) y PK. CA3 10/página y filtros Segmento, Línea, Clúster,
Rango_cluster: `GetCurrentWeightedProfitabilityHomeLoanParamsUseCase`. CA4 orden: repositorio. CA5 reemplazo total: `replace_all`. CA6 solo Excel, estructura, columnas
adicionales ignoradas: sin endpoints de edición; `validate_file`. CA7 escala: `check_escala`. Ponderación: `validate_file`.

## Cambios propuestos a archivos reales (no aplicados)
Ninguno a SP reales. Registrar `rp_actual_vivienda` en el despacho de tipos y `VIEWS_BY_PARAM_TYPE["rp_actual_vivienda"] = "ADMMPP_PR.VW_VIV_TASAS_RENTAB_POND_ACT"`; cambiar la auditoría propuesta por `FileLoadControlRepository`.

## Lo que NO se pudo validar sin el banco
DDL real de `TBL/VW/SP_MERGE_TASAS_RENTAB_POND_ACT` y `CONFIG_JSON_CWP` (S020-4 se tomó de Kora, no del código) y si sirven para Vivienda; el código real de `current_weighted_profitability.py` y de su repositorio;
el script de `SP_MERGE_VIV_FACTOR_AJUSTE_FTP`; DDL real de Clúster, Rango Clúster, Líneas y auditoría; ejecución en SQL Server (sintaxis, `OPENJSON`, colación, rendimiento); runtime de Azure Functions;
compilación Angular; autenticación/roles; archivos > 20.000 filas; pipeline; los 3 puntos por confirmar con el negocio.
