# Cambios por capa de la Ola 2 y su validación (sandbox, SF-216)

Estado de cada afirmación: **VERIFICADO** = ejecutado aquí; **ESCRITO, NO EJECUTADO** = revisado a mano, sin entorno para correrlo.
El código real del banco **no está en el repositorio**: se construyó sobre el sandbox del piloto VIV_018 y por cada HU se indica qué
cambio se aplicaría en cada archivo real (nombres tomados de Kora: `molde_parametro_pricing`, `pricing_personas_backend_mpp_func_app`).

## Motor genérico (se introduce en el commit de VIV_022; lo usan las 6 HU y el piloto)
| Capa | Cambio en el sandbox | Equivalente real | Validación |
| --- | --- | --- | --- |
| Backend | `specs.py` (un `ParamSpec` por parámetro: columnas, llave, orden, filtros, objetos SQL); `domain.validate_file` genérico (catálogo, entero con rango, porcentaje fracción 4 decimales, Sí/No, duplicado S0); `LoadParamUseCase`; `GetParamsUseCase`; `registry.py` | `application/registry/param_types_registry.py` (+ un `load_*_use_case.py` por tipo y su `CONFIG_JSON_*`) | **VERIFICADO** (pruebas `unittest`) |
| Repositorio | Puerto `ParamRepository`; adaptador en memoria (datos y auditoría por tipo) y adaptador SQL (pyodbc) armado desde el spec | `infrastructure/` (repositorios genéricos «tabla única» y SP) | En memoria **VERIFICADO**; SQL **ESCRITO, NO EJECUTADO** |
| SQL | `tools/generar_sql.py` genera tablas de apoyo (`10_tablas_apoyo_ola2.sql`), y por HU `TBL_`, `VW_`, auditoría, `SP_MERGE_`, `SP_AUDITAR_RECHAZO_` (`2x_viv_0xx.sql`) y `98_reiniciar_ola2.sql` | `ADMMPP.TBL_*`, `ADMMPP.VW_*`, `ADMMPP_PR.SP_MERGE_*` | **ESCRITO, NO EJECUTADO** (sin SQL Server) |
| Front | `tools/generar_snippet_front.py` genera el snippet `ParameterDefinition` de cada HU; la pantalla `front/sandbox` ahora es genérica (lee `GET /sandbox/meta`) | `parameter-definitions.config.ts` | Snippets **NO COMPILADOS**; JS con `node --check`; flujo HTTP verificado; **no se abrió en navegador** |
| Pruebas | `tests/param_suite.py` (suite común) + un archivo `test_viv_0xx_*.py` por HU; `generate_fixtures.py` genera 6 Excel ficticios por HU | — | **VERIFICADO** |

Para cambiar un supuesto (columna, rango, orden, nombre de objeto): editar el spec en `specs.py`, luego
`python3 tools/generar_sql.py && python3 tools/generar_snippet_front.py && python3 tests/fixtures/generate_fixtures.py`.

## VIV_022 Cumplimiento RO Vivienda (`cumplimiento_ro_vivienda`)
| Capa | Archivo real y cambio | Sandbox | Validación |
| --- | --- | --- | --- |
| Front | `parameter-definitions.config.ts`: añadir la entrada `CUMPLIMIENTO_RO_VIVIENDA_DEFINITION` (`viewType 'table'`, `products [VIVIENDA]`, `supportsFileUpload`, `readOnly`, `excelColumns`, `sortFields`, `catalogs`) | `front/parameter-definitions.cumplimiento-ro-vivienda.snippet.ts` | No compilado |
| Backend | variable `CONFIG_JSON_CUMPLIMIENTO_RO_VIVIENDA` con `VALID_COLUMNS` (7); registrar el tipo en `param_types_registry.py` con su `load_*_use_case.py` (molde `actp`); entrada en `VIEWS_BY_PARAM_TYPE` | spec `CUMPLIMIENTO_RO` en `specs.py` | Verificado en memoria |
| SQL | `TBL_CUMPLIMIENTO_RO_VIVIENDA` (llave de 6 campos, CHECK -1..1), `VW_CUMPLIMIENTO_RO_VIVIENDA`, `SP_MERGE_CUMPLIMIENTO_RO_VIVIENDA` (reemplazo total). **No se reutilizan** `SP_MERGE_TASAS_AJU_CUMPLMNT_RO` / `VW_TASAS_AJUSTE_CUMPLIMIENTO_RO` (de LI) por la decisión de diseño; si el banco decide extender el existente, el cambio es añadir Línea y Destino (y producto) a esa tabla | `db/sql/21_viv_022.sql` | No ejecutado |

Reglas de la HU y dónde se cubren: CA1 último cargue (`get_last_load`); CA2 llave de 6 campos y mensaje S0 (`validate_file`, SP);
CA3 10 por página; CA4 orden alfabético por los 6 campos y filtros por los mismos campos; CA5 reemplazo total solo si todo valida
(`replace_all` atómico); CA6 valida estructura e ignora columnas adicionales; rango -100 % a 100 % con 4 decimales (acepta negativos y cero).

## VIV_016 CoR por PI Vivienda (`cor_pi_vivienda`)
| Capa | Archivo real y cambio | Sandbox | Validación |
| --- | --- | --- | --- |
| Front | `parameter-definitions.config.ts`: entrada `COR_PI_VIVIENDA_DEFINITION` (`table`, `supportsFileUpload`, `readOnly`; catálogos `segments_catalog` y el de estado de garantía/líneas por confirmar) | `front/parameter-definitions.cor-pi-vivienda.snippet.ts` | No compilado |
| Backend | `CONFIG_JSON_COR_PI_VIVIENDA` (7 columnas), registro en `param_types_registry.py` (molde `corpi`), `VIEWS_BY_PARAM_TYPE` → `VW_COR_PI_VIVIENDA`; porcentaje y booleano ya cubiertos por el motor | spec `COR_PI` | Verificado en memoria |
| SQL | `TBL_COR_PI_VIVIENDA` (llave de 6 campos con DECIMAL y BIT, CHECK 0..1), `VW_COR_PI_VIVIENDA` (`SUBROGACION DESC` = Sí primero), `SP_MERGE_COR_PI_VIVIENDA`. Se dejan `SP_MERGE_COSTOS_RIESGO_PI` / `VW_COSTOS_RIESGO_PI` (LI) sin tocar | `db/sql/22_viv_016.sql` | No ejecutado |

Cobertura de CA: CA1 último cargue; CA2 llave de 6 campos; CA3 mensaje S0 con la llave; CA4 10 por página y filtros por los campos de la llave;
CA5 orden; CA6 reemplazo total y estructura (ignora columnas extra); CA7 sin edición ni borrado.

## VIV_015 CoR por Score Vivienda (`cor_score_vivienda`)
| Capa | Archivo real y cambio | Sandbox | Validación |
| --- | --- | --- | --- |
| Front | `parameter-definitions.config.ts`: entrada `COR_SCORE_VIVIENDA_DEFINITION` (`table`, `supportsFileUpload`, `readOnly`, 8 `excelColumns`, `sortFields` de S015-1) | `front/parameter-definitions.cor-score-vivienda.snippet.ts` | No compilado |
| Backend | `CONFIG_JSON_COR_SCORE_VIVIENDA` (8 columnas), registro en `param_types_registry.py` (molde `cor`), `VIEWS_BY_PARAM_TYPE` → `VW_COR_SCORE_VIVIENDA` | spec `COR_SCORE` | Verificado en memoria |
| SQL | `TBL_COR_SCORE_VIVIENDA` (llave de 7 campos; CHECK plazo y score 0..1000, monto ≥ 0, CoR 0..1), `VW_COR_SCORE_VIVIENDA` (orden S015-1), `SP_MERGE_COR_SCORE_VIVIENDA`. `SP_MERGE_COSTOS_RIESGO`/`VW_COSTOS_RIESGO` (LI) quedan intactos | `db/sql/23_viv_015.sql` | No ejecutado |

## VIV_019 Otros ingresos y egresos (`otros_ing_egr_vivienda`)
| Capa | Archivo real y cambio | Sandbox | Validación |
| --- | --- | --- | --- |
| Front | `parameter-definitions.config.ts`: entrada `OTROS_ING_EGR_VIVIENDA_DEFINITION` (`table`, `supportsFileUpload`, `readOnly`, 5 `excelColumns`, 4 `sortFields`) | `front/parameter-definitions.otros-ing-egr-vivienda.snippet.ts` | No compilado |
| Backend | `CONFIG_JSON_OTROS_ING_EGR_VIVIENDA` (5 columnas), registro en `param_types_registry.py` (molde `oie`; caso de uso con validación de plazo contra producto/plazos), `VIEWS_BY_PARAM_TYPE` → `VW_OTROS_ING_EGR_VIVIENDA` | spec `OTROS_ING_EGR` | Verificado en memoria |
| SQL | `TBL_OTROS_ING_EGR_VIVIENDA` (llave de 4 campos, CHECK -1..1), `VW_OTROS_ING_EGR_VIVIENDA`, `SP_MERGE_OTROS_ING_EGR_VIVIENDA` (con `@PRODUCTO`). `SP_MERGE_TASAS_OTROS_ING_EGR_NAMV` / `TBL_TASAS_OTROS_ING_EGR_NAMV` (LI) quedan intactos | `db/sql/24_viv_019.sql` | No ejecutado |

## VIV_021 RO Vivienda (`ro_vivienda`)
| Capa | Archivo real y cambio | Sandbox | Validación |
| --- | --- | --- | --- |
| Front | `parameter-definitions.config.ts`: entrada `RO_VIVIENDA_DEFINITION` (`table`, `supportsFileUpload`, `readOnly`, 11 `excelColumns`, `sortFields` de 9 campos, 6 filtros) | `front/parameter-definitions.ro-vivienda.snippet.ts` | No compilado |
| Backend | `CONFIG_JSON_RO_VIVIENDA` (11 columnas), registro en `param_types_registry.py` (molde `tp`/`ctp`), `VIEWS_BY_PARAM_TYPE` → `VW_RO_VIVIENDA`. Si el cálculo de tasa de Vivienda debe leer la RO, habría que añadir la consulta equivalente a `SP_OBTENER_RENTAB_OBJ` (no incluida: fuera de alcance de la HU) | spec `RO_VIVIENDA` | Verificado en memoria |
| SQL | `TBL_RO_VIVIENDA` (llave de 9 campos, CHECK score y plazo 0..1000, monto ≥ 0, RO y cumplimiento -1..1), `VW_RO_VIVIENDA`, `SP_MERGE_RO_VIVIENDA`. `SP_MERGE_TASAS_RENTABILIDAD_OBJ` (LI) intacto | `db/sql/25_viv_021.sql` | No ejecutado |

## VIV_014 Factor Ajuste FTP (`factor_ajuste_ftp_vivienda`): cargue Excel y edición manual
| Capa | Archivo real y cambio | Sandbox | Validación |
| --- | --- | --- | --- |
| Front | `parameter-definitions.config.ts`: entrada `FACTOR_AJUSTE_FTP_VIVIENDA_DEFINITION` con `viewType 'table'`, `supportsFileUpload: true`, `editButton: true` (sin `deleteButton`), 4 `excelColumns`; el formulario de edición solo habilita el factor (`isPercentage`, de -100 % a 100 %). Llamada a `updatePersonalParameter` del servicio `personalParameters.service.ts` | `front/parameter-definitions.factor-ajuste-ftp-vivienda.snippet.ts`; pantalla sandbox con botón «Editar» (sintaxis JS comprobada; no abierta en navegador) | No compilado |
| Backend | `CONFIG_JSON_FACTOR_AJUSTE_FTP_VIVIENDA` (4 columnas) y registro en `param_types_registry.py` con `load_*_use_case.py` para el Excel **y** un caso de uso de edición (base `base_dto_crud_use_case`, solo actualización) con su DTO; ruta `update-param` PUT ya existe en el backend real (`update_param`) | `update_param_use_case.py`, `handlers.update_param`, ruta `update-param` en `function_app.py` y `local_runner.py`, spec `FACTOR_AJUSTE_FTP` | Caso de uso, endpoint y runner: **verificado**; `function_app.py`: **escrito, no ejecutado** |
| SQL | `TBL_FACTOR_AJUSTE_FTP_VIVIENDA` (llave de 3 campos, CHECK -1..1), `VW_FACTOR_AJUSTE_FTP_VIVIENDA`, `SP_MERGE_FACTOR_AJUSTE_FTP_VIVIENDA` (valida el par producto-plazo), `SP_ACTUALIZAR_FACTOR_AJUSTE_FTP_VIVIENDA` (edición de un registro existente, error 50020 si no existe, auditoría `EDICION` con valor anterior y nuevo). Real: o bien un `SP_CRUD_*` del molde de CRUD manual, o este SP | `db/sql/26_viv_014.sql` | No ejecutado |

Cobertura de CA: CA1 última actualización (cargue o edición); CA2 llave y mensaje; CA3 10 por página y filtros por los 3 campos; CA4 orden;
CA5 reemplazo total solo si es exitoso y estructura; CA6 edición manual con las mismas validaciones y trazabilidad.
