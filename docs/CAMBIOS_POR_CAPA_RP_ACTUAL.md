# Cambios por capa y su validación - HU VIV_020 RP Actual Vivienda (sandbox, SF-216, Ola 5)

Estado: **VERIFICADO** = ejecutado aquí; **ESCRITO, NO EJECUTADO** = revisado a mano, sin entorno para correrlo.
El código real del banco no está en el repositorio: esto es código propio del sandbox. La columna «Cambio real equivalente»
dice qué se aplicaría en cada archivo real (nombres reales según Kora; el contenido real **no** se pudo ver).

| Capa | Archivo del sandbox | Cambio real equivalente | Validación |
| --- | --- | --- | --- |
| **SQL** | `db/sql/20_tablas_apoyo_cluster.sql` | Reutilizar las tablas administrables reales Clúster (TO_098) y Rango Clúster (TO_099); no se crean | **NO EJECUTADO** |
| | `21_tbl_rp_actual_vivienda.sql` | Tabla nueva `ADMMPP.TBL_*` (o añadir `LINEA` a `TBL_TASAS_RENTAB_POND_ACT` si el banco decide extender): llave de 5 campos, 4 decimales, CHECK de rangos | **NO EJECUTADO** |
| | `22_vw_rp_actual_vivienda.sql` | Vista de la grilla con orden CA4 (equivale a `VW_TASAS_RENTAB_POND_ACT`) | **NO EJECUTADO** |
| | `23_tbl_auditoria_...`, `25_sp_registrar_rechazo_...` | Usar `TBL_CONFIG_AUDITORIA_PARAMETROS` real y el control de cargues | **NO EJECUTADO** |
| | `24_sp_merge_rp_actual_vivienda.sql` | `ADMMPP_PR.SP_MERGE_TASAS_RENTAB_POND_ACT` o su copia de Vivienda: reemplazo total en una transacción; revalida duplicado, ponderación, escala, rangos y catálogos | **NO EJECUTADO** (sin SQL Server); la lógica equivalente sí está probada en Python |
| **Backend** | `backend/mpp_opex/rp_actual_config.py` | `CONFIG_JSON_<TIPO>` con `VALID_COLUMNS` (9) + `VIEWS_BY_PARAM_TYPE`; banderas de las validaciones por confirmar | **VERIFICADO** |
| | `rp_actual_domain.py` | Validaciones en el caso de uso de cargue real (`load_*_use_case.py`): estructura, rangos, duplicado S0, escala S020-2, ponderación S020-3, Piso<=Techo opcional | **VERIFICADO** |
| | `load_rp_actual_use_case.py`, `rp_actual_queries.py`, `rp_actual_ports.py` | Caso de uso de cargue y consulta; puerto con 6 operaciones | **VERIFICADO** |
| | `adapters/in_memory_rp_actual.py` | Solo sandbox | **VERIFICADO** |
| | `adapters/sql_server_rp_actual.py` | Equivalente a la capa de datos real (pyodbc) | **NO EJECUTADO** |
| | `registry.py`, `handlers.py`, `local_runner.py`, `function_app.py` | Registrar el tipo en el registro de tipos (`param_types_registry`/`VIEWS_BY_PARAM_TYPE`); un repositorio por tipo (`build_repositories`), compatible con el piloto | Runner y handlers **VERIFICADO**; `function_app.py` solo compila (`py_compile`), **NO EJECUTADO** |
| **Front** | `front/parameter-definitions.rp-actual-vivienda.snippet.ts` | Entrada `ParameterDefinition` en `parameter-definitions.config.ts` (9 columnas, 4 filtros, 3 catálogos, `readOnly`, `supportsFileUpload`) | **NO COMPILADO** |
| | `front/sandbox/rp_actual.html` + `rp_actual.js` | Solo sandbox (no es el módulo Angular) | Sintaxis JS con `node --check`; flujo por HTTP verificado; **no se abrió en un navegador** |
| **Pruebas** | `tests/test_rp_actual.py` (39), `tests/fixtures/generate_fixtures_rp_actual.py` + 8 Excel | Equivalente a las pruebas del módulo real | **VERIFICADO** |

## Reglas de la HU y dónde se cubren
CA1 último cargue: `get_last_load`. CA2 duplicado (S0 con 5 campos): `validate_file` y SP. CA3 10/página y filtros Segmento, Línea, Clúster,
Rango_cluster: `RpActualGetParamsUseCase`. CA4 orden: repos y vista. CA5 reemplazo total: `replace_all`. CA6 solo Excel, estructura, columnas
adicionales ignoradas: sin endpoints de edición; `validate_file`. CA7 escala: `check_escala`. Regla de ponderación: `validate_file`.

## Lo que NO se pudo validar sin el banco
DDL real de `TBL/VW/SP_MERGE_TASAS_RENTAB_POND_ACT` y `CONFIG_JSON_CWP` (S020-4 se tomó de Kora, no del código) y si sirven para Vivienda; DDL real de
Clúster, Rango Clúster, Líneas y auditoría; ejecución en SQL Server (sintaxis, `OPENJSON`, colación, rendimiento); runtime de Azure Functions;
compilación Angular y nombres reales de catálogos del front; autenticación/roles; archivos > 20.000 filas; pipeline; los 3 puntos por confirmar con el negocio.
