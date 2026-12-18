# Cambios por capa de la Ola 2 y su validación (sandbox, SF-216)

Estado de cada afirmación: **VERIFICADO** = ejecutado aquí; **ESCRITO, NO EJECUTADO** = revisado a mano, sin entorno para correrlo.
El código real del banco **no está en el repositorio**: se construyó sobre el sandbox del piloto VIV_018 y por cada HU se indica qué
cambio se aplicaría en cada archivo real (nombres tomados de Kora: `molde_parametro_pricing`, `pricing_personas_backend_mpp_func_app`).

## Base común de la Ola 2 (refactor a estándares MPP; la usan las 6 HU y el piloto)
Capas: API/Controller -> Use Case -> Repository -> SQL Server; Domain en `domain/entities/parameters_home_loan/`. Sin motor genérico por `specs.py`:
cada parámetro tiene su propia entidad, repositorio y casos de uso, que heredan de bases comunes **porque los 6 solo difieren en nombres, columnas y reglas de valor**
(desviación documentada: «una base compartida en vez de código duplicado»; no se añade ninguna capa).
| Capa | Archivo del sandbox | Equivalente real | Validación |
| --- | --- | --- | --- |
| API | `api/home_loan_params_controller.py` + `home_loan_params_blueprint.py` (un solo controlador: el contrato selecciona el tipo con `?paramType=`) | controlador/blueprint real de parámetros | **VERIFICADO** (pruebas HTTP); `function_app.py` **ESCRITO, NO EJECUTADO** |
| Use Case | `load_<entidad>_params_use_case.py` (columnas y reglas de valor declarativas con `HomeLoanParamColumn`), `get_<entidad>_params_use_case.py`, `update_ftp_rate_home_loan_param_use_case.py` (solo VIV_014); bases `load_/get_/update_home_loan_param(s)_use_case.py` y `get_home_loan_param_audit_use_case.py` | `load_*_use_case.py`, `get_*_use_case.py` reales | **VERIFICADO** |
| Repository | `<entidad>_home_loan_repository.py` (tabla, vista, SP, catálogos, columna -> atributo); base `home_loan_param_repository.py` (pyodbc, consultas parametrizadas, sin reglas de negocio); doble `in_memory_*` | `*_repository.py` reales | En memoria **VERIFICADO**; SQL **ESCRITO, NO EJECUTADO** |
| Domain | `<entidad>_home_loan.py` (`@dataclass`, atributos snake_case), `home_loan_param_audit.py`, `home_loan_catalogs.py` | `domain/entities/` | **VERIFICADO** |
| SQL | `tools/generar_sql.py` lee las clases y genera `10_tablas_apoyo_ola2.sql`, `21..26_viv_0xx.sql` y `98_reiniciar_ola2.sql`; `tools/nombres_mpp.py` aplica la regla de 30 caracteres | `ADMMPP.TBL_*`, `ADMMPP_PR.VW_*`, `ADMMPP_PR.SP_*` | **ESCRITO, NO EJECUTADO**; una prueba exige que db/sql coincida con el generador y que ningun nombre pase de 30 |
| Front | `tools/generar_snippet_front.py` genera el snippet `ParameterDefinition` de cada HU; la pantalla `front/sandbox` es genérica (`GET /sandbox/meta`) | `parameter-definitions.config.ts` | Snippets **NO COMPILADOS** |
| Pruebas | `tests/param_suite.py` (suite común) + un `test_viv_0xx_*.py` por HU + `test_sql_names.py` | — | **VERIFICADO** |

Regla de reutilización (la misma para las 6): se reutiliza/extiende el componente real de Libre Inversión solo si tabla, llave y columnas coinciden; en ninguna HU coinciden
(Kora no trae los `CONFIG_JSON_*` de LI, ver `PUNTO_TECNICO_OLA2.md`), por eso cada una tiene su componente propio de Vivienda y se documenta abajo el cambio a aplicar en el archivo real.

Cambiar un supuesto (columna, rango, orden, nombre): editar la clase del repositorio/caso de uso y correr
`python3 tools/generar_sql.py && python3 tools/generar_snippet_front.py && python3 tests/fixtures/generate_fixtures.py`.

### Nombres SQL (todos <= 30 caracteres, verificado por `tests/test_sql_names.py`)
| HU | Tabla | Vista (ADMMPP_PR) | SP merge | SP rechazo | Auditoría |
| --- | --- | --- | --- | --- | --- |
| VIV_014 | TBL_VIV_FACTOR_AJUSTE_FTP | VW_VIV_FACTOR_AJUSTE_FTP | SP_MERGE_VIV_FACTOR_AJUSTE_FTP (referencia) + SP_CRUD_VIV_FACTOR_AJUSTE_FTP | SP_RCHZ_VIV_FACTOR_AJUSTE_FTP | TBL_VIV_AUD_FACTOR_AJUSTE_FTP |
| VIV_022 | TBL_VIV_AJU_CUMPLMNT_RO | VW_VIV_AJU_CUMPLMNT_RO | SP_MERGE_VIV_AJU_CUMPLMNT_RO | SP_RCHZ_VIV_AJU_CUMPLMNT_RO | TBL_VIV_AUD_AJU_CUMPLMNT_RO |
| VIV_016 | TBL_VIV_COR_PI | VW_VIV_COR_PI | SP_MERGE_VIV_COR_PI | SP_MERGE_VIV_RECHAZ_COR_PI | TBL_VIV_AUDITORIA_COR_PI |
| VIV_015 | TBL_VIV_COR_SCORE | VW_VIV_COR_SCORE | SP_MERGE_VIV_COR_SCORE | SP_MERGE_VIV_RECHAZ_COR_SCORE | TBL_VIV_AUDITORIA_COR_SCORE |
| VIV_019 | TBL_VIV_OTROS_ING_EGR | VW_VIV_OTROS_ING_EGR | SP_MERGE_VIV_OTROS_ING_EGR | SP_RCHZ_VIV_OTROS_ING_EGR | TBL_VIV_AUD_OTROS_ING_EGR |
| VIV_021 | TBL_VIV_RENTAB_OBJ (rentabilidad objetivo + cumplimiento RO en una tabla) | VW_VIV_RENTAB_OBJ | SP_MERGE_VIV_RENTAB_OBJ | SP_MERGE_VIV_RECHAZ_RENTAB_OBJ | TBL_VIV_AUDITORIA_RENTAB_OBJ |

Columnas con prefijo de tipo (STR_, NUM_, DTM_, BLN_); catálogos: `TBL_SEGMENTOS`, `TBL_VIV_LINEAS_CREDITO`, `TBL_VIV_DESTINOS`, `TBL_VIV_TIPOS_TASA`, `TBL_VIV_ESTADOS_GARANTIA`,
`TBL_PRODUCTOS`, `TBL_CLUSTERS`, `TBL_RANGOS_CLUSTER`, `TBL_VIV_PRODUCTO_PLAZOS`. Todos los SP quedan marcados «por alinear con SP_MERGE_VIV_FACTOR_AJUSTE_FTP» (script real no disponible).

## VIV_022 Cumplimiento RO Vivienda (`cumplimiento_ro_vivienda`)
| Capa | Archivo real y cambio | Sandbox | Validación |
| --- | --- | --- | --- |
| Front | `parameter-definitions.config.ts`: añadir la entrada `CUMPLIMIENTO_RO_VIVIENDA_DEFINITION` (`viewType 'table'`, `products [VIVIENDA]`, `supportsFileUpload`, `readOnly`, `excelColumns`, `sortFields`, `catalogs`) | `front/parameter-definitions.cumplimiento-ro-vivienda.snippet.ts` | No compilado |
| Backend | variable `CONFIG_JSON_CUMPLIMIENTO_RO_VIVIENDA` con `VALID_COLUMNS` (7); caso de uso `load_adjustment_compliance_target_profitability_home_loan_params_use_case.py` y repositorio `adjustmentComplianceTargetProfitability_repository.py` (reales: extender con Línea, Destino, tipo de tasa y clúster, o usar los propios de Vivienda); entrada en `VIEWS_BY_PARAM_TYPE` | `AdjustmentComplianceTargetProfitabilityHomeLoan*` (entidad, repositorio, casos de uso) | Verificado en memoria |
| SQL | `TBL_VIV_AJU_CUMPLMNT_RO` (llave de 6 campos, CHECK -1..1), `VW_VIV_AJU_CUMPLMNT_RO`, `SP_MERGE_VIV_AJU_CUMPLMNT_RO` (reemplazo total). **No se reutilizan** `SP_MERGE_TASAS_AJU_CUMPLMNT_RO` / `VW_TASAS_AJUSTE_CUMPLIMIENTO_RO` (de LI) por la decisión de diseño; si el banco decide extender el existente, el cambio es añadir Línea y Destino (y producto) a esa tabla | `db/sql/21_viv_022.sql` | No ejecutado |

Reglas de la HU y dónde se cubren: CA1 último cargue (`get_last_load`); CA2 llave de 6 campos y mensaje S0 (caso de uso de cargue, SP);
CA3 10 por página; CA4 orden alfabético por los 6 campos y filtros por los mismos campos; CA5 reemplazo total solo si todo valida
(`replace_all` atómico del repositorio); CA6 valida estructura e ignora columnas adicionales; rango -100 % a 100 % con 4 decimales (acepta negativos y cero).

## VIV_016 CoR por PI Vivienda (`cor_pi_vivienda`)
| Capa | Archivo real y cambio | Sandbox | Validación |
| --- | --- | --- | --- |
| Front | `parameter-definitions.config.ts`: entrada `COR_PI_VIVIENDA_DEFINITION` (`table`, `supportsFileUpload`, `readOnly`; catálogos `segments_catalog` y el de estado de garantía/líneas por confirmar) | `front/parameter-definitions.cor-pi-vivienda.snippet.ts` | No compilado |
| Backend | `CONFIG_JSON_COR_PI_VIVIENDA` (7 columnas), `risk_cost_pi.py` / `corpi_repository.py` reales: añadir Línea, Subrogación y Estado_garantía o usar los propios de Vivienda, `VIEWS_BY_PARAM_TYPE` → `VW_VIV_COR_PI`; porcentaje y booleano ya cubiertos por el motor | `RiskCostPiHomeLoan*` | Verificado en memoria |
| SQL | `TBL_VIV_COR_PI` (llave de 6 campos con DECIMAL y BIT, CHECK 0..1), `VW_VIV_COR_PI` (`SUBROGACION DESC` = Sí primero), `SP_MERGE_VIV_COR_PI`. Se dejan `SP_MERGE_COSTOS_RIESGO_PI` / `VW_COSTOS_RIESGO_PI` (LI) sin tocar | `db/sql/22_viv_016.sql` | No ejecutado |

Cobertura de CA: CA1 último cargue; CA2 llave de 6 campos; CA3 mensaje S0 con la llave; CA4 10 por página y filtros por los campos de la llave;
CA5 orden; CA6 reemplazo total y estructura (ignora columnas extra); CA7 sin edición ni borrado.

## VIV_015 CoR por Score Vivienda (`cor_score_vivienda`)
| Capa | Archivo real y cambio | Sandbox | Validación |
| --- | --- | --- | --- |
| Front | `parameter-definitions.config.ts`: entrada `COR_SCORE_VIVIENDA_DEFINITION` (`table`, `supportsFileUpload`, `readOnly`, 8 `excelColumns`, `sortFields` de S015-1) | `front/parameter-definitions.cor-score-vivienda.snippet.ts` | No compilado |
| Backend | `CONFIG_JSON_COR_SCORE_VIVIENDA` (8 columnas), `risk_cost.py` / `cor_repository.py` / `load_cor_params_use_case.py` reales: columnas nuevas de Vivienda, `VIEWS_BY_PARAM_TYPE` → `VW_VIV_COR_SCORE` | `RiskCostHomeLoan*` | Verificado en memoria |
| SQL | `TBL_VIV_COR_SCORE` (llave de 7 campos; CHECK plazo y score 0..1000, monto ≥ 0, CoR 0..1), `VW_VIV_COR_SCORE` (orden S015-1), `SP_MERGE_VIV_COR_SCORE`. `SP_MERGE_COSTOS_RIESGO`/`VW_COSTOS_RIESGO` (LI) quedan intactos | `db/sql/23_viv_015.sql` | No ejecutado |

## VIV_019 Otros ingresos y egresos (`otros_ing_egr_vivienda`)
| Capa | Archivo real y cambio | Sandbox | Validación |
| --- | --- | --- | --- |
| Front | `parameter-definitions.config.ts`: entrada `OTROS_ING_EGR_VIVIENDA_DEFINITION` (`table`, `supportsFileUpload`, `readOnly`, 5 `excelColumns`, 4 `sortFields`) | `front/parameter-definitions.otros-ing-egr-vivienda.snippet.ts` | No compilado |
| Backend | `CONFIG_JSON_OTROS_ING_EGR_VIVIENDA` (5 columnas), `other_income_expenses.py` / `other_income_expense_repository.py` / `load_other_income_expense_use_case.py` reales (validación de plazo contra producto/plazos), `VIEWS_BY_PARAM_TYPE` → `VW_VIV_OTROS_ING_EGR` | `OtherIncomeExpensesHomeLoan*` | Verificado en memoria |
| SQL | `TBL_VIV_OTROS_ING_EGR` (llave de 4 campos, CHECK -1..1), `VW_VIV_OTROS_ING_EGR`, `SP_MERGE_VIV_OTROS_ING_EGR` (con `@PRODUCTO`). `SP_MERGE_TASAS_OTROS_ING_EGR_NAMV` / `TBL_TASAS_OTROS_ING_EGR_NAMV` (LI) quedan intactos | `db/sql/24_viv_019.sql` | No ejecutado |

## VIV_021 RO Vivienda (`ro_vivienda`)
| Capa | Archivo real y cambio | Sandbox | Validación |
| --- | --- | --- | --- |
| Front | `parameter-definitions.config.ts`: entrada `RO_VIVIENDA_DEFINITION` (`table`, `supportsFileUpload`, `readOnly`, 11 `excelColumns`, `sortFields` de 9 campos, 6 filtros) | `front/parameter-definitions.ro-vivienda.snippet.ts` | No compilado |
| Backend | `CONFIG_JSON_RO_VIVIENDA` (11 columnas), `target_profitability.py` + `compliance_target_profitability.py` / `targetProfitability_repository.py` + `complianceTargetProfitability_repository.py` / `load_targetProfitability_params_use_case.py` reales (en Vivienda una sola entidad lleva ambos valores), `VIEWS_BY_PARAM_TYPE` → `VW_VIV_RENTAB_OBJ`. Si el cálculo de tasa de Vivienda debe leer la RO, habría que añadir la consulta equivalente a `SP_OBTENER_RENTAB_OBJ` (no incluida: fuera de alcance de la HU) | `TargetProfitabilityHomeLoan*` | Verificado en memoria |
| SQL | `TBL_VIV_RENTAB_OBJ` (llave de 9 campos, CHECK score y plazo 0..1000, monto ≥ 0, RO y cumplimiento -1..1), `VW_VIV_RENTAB_OBJ`, `SP_MERGE_VIV_RENTAB_OBJ`. `SP_MERGE_TASAS_RENTABILIDAD_OBJ` (LI) intacto | `db/sql/25_viv_021.sql` | No ejecutado |

## VIV_014 Factor Ajuste FTP (`factor_ajuste_ftp_vivienda`): cargue Excel y edición manual
| Capa | Archivo real y cambio | Sandbox | Validación |
| --- | --- | --- | --- |
| Front | `parameter-definitions.config.ts`: entrada `FACTOR_AJUSTE_FTP_VIVIENDA_DEFINITION` con `viewType 'table'`, `supportsFileUpload: true`, `editButton: true` (sin `deleteButton`), 4 `excelColumns`; el formulario de edición solo habilita el factor (`isPercentage`, de -100 % a 100 %). Llamada a `updatePersonalParameter` del servicio `personalParameters.service.ts` | `front/parameter-definitions.factor-ajuste-ftp-vivienda.snippet.ts`; pantalla sandbox con botón «Editar» (sintaxis JS comprobada; no abierta en navegador) | No compilado |
| Backend | `CONFIG_JSON_FACTOR_AJUSTE_FTP_VIVIENDA` (4 columnas) y `ftp_rate.py` / `ftp_rate_repository.py` / `load_ftp_params_use_case.py` reales para el Excel y un caso de uso de edición (solo actualización); ruta `update-param` PUT ya existe en el backend real (`update_param`) | `update_ftp_rate_home_loan_param_use_case.py`, `update_param` del controlador, ruta `update-param`, `FtpRateHomeLoan*` | Caso de uso, endpoint y runner: **verificado**; `function_app.py`: **escrito, no ejecutado** |
| SQL | `TBL_VIV_FACTOR_AJUSTE_FTP` (llave de 3 campos, CHECK -1..1), `VW_VIV_FACTOR_AJUSTE_FTP`, `SP_MERGE_VIV_FACTOR_AJUSTE_FTP` (valida el par producto-plazo), `SP_CRUD_VIV_FACTOR_AJUSTE_FTP` (edición de un registro existente, error 50020 si no existe, auditoría `EDICION` con valor anterior y nuevo). `SP_CRUD_*` es la familia real de edición | `db/sql/26_viv_014.sql` | No ejecutado |

Cobertura de CA: CA1 última actualización (cargue o edición); CA2 llave y mensaje; CA3 10 por página y filtros por los 3 campos; CA4 orden;
CA5 reemplazo total solo si es exitoso y estructura; CA6 edición manual con las mismas validaciones y trazabilidad.
