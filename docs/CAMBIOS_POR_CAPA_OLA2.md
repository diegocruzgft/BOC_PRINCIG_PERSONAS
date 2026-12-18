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
| SQL | `tools/generar_sql.py` lee las clases y genera `10_tablas_apoyo_ola2.sql`, `21_/24_/25_viv_0xx.sql` (nuevos), `20_` y `27_..29_replica_real_*.sql` (réplicas) y `30_propuesta_*.sql` y `98_reiniciar_ola2.sql`; `tools/nombres_mpp.py` aplica la regla de 30 caracteres | `ADMMPP.TBL_*`, `ADMMPP_PR.VW_*`, `ADMMPP_PR.SP_*` | **ESCRITO, NO EJECUTADO**; una prueba exige que db/sql coincida con el generador y que ningun nombre pase de 30 |
| Front | `tools/generar_snippet_front.py` genera el snippet `ParameterDefinition` de cada HU; la pantalla `front/sandbox` es genérica (`GET /sandbox/meta`) | `parameter-definitions.config.ts` | Snippets **NO COMPILADOS** |
| Pruebas | `tests/param_suite.py` (suite común) + un `test_viv_0xx_*.py` por HU + `test_sql_names.py` | — | **VERIFICADO** |

Regla de reutilización (la misma para las 6): se reutiliza/extiende el componente real de Libre Inversión solo si tabla, llave y columnas coinciden; en ninguna HU coinciden
(Kora no trae los `CONFIG_JSON_*` de LI, ver `PUNTO_TECNICO_OLA2.md`), por eso cada una tiene su componente propio de Vivienda y se documenta abajo el cambio a aplicar en el archivo real.

Cambiar un supuesto (columna, rango, orden, nombre): editar la clase del repositorio/caso de uso y correr
`python3 tools/generar_sql.py && python3 tools/generar_snippet_front.py && python3 tests/fixtures/generate_fixtures.py`.

### Alineación al patrón del SP real (SF-216, requests c61257a2 y 5625b99c)
Referencia: `SP_MERGE_VIV_FACTOR_AJUSTE_FTP` real (firma `@items_json NVARCHAR(MAX), @truncate BIT = 0`, salida de una fila `ok, message, insertados, actualizados, afectados`,
validaciones con SELECT + RETURN sin THROW, 14 pasos). No se copia el script del banco: se sigue el patrón documentado. Se retiró toda marca «por alinear».
| HU | Estado en el banco | Qué hay en el repositorio | Mensaje de duplicado aplicado |
| --- | --- | --- | --- |
| VIV_014 | **YA EXISTE** (`TBL_VIV_FACTOR_AJUSTE_FTP`, `ADMMPP.VW_VIV_FACTOR_AJUSTE_FTP`, `SP_MERGE_VIV_FACTOR_AJUSTE_FTP`) | Solo réplica para sandbox (`20_replica_real_tablas_vistas.sql`, `27_replica_real_sp_viv_014.sql`), rotulada «réplica del DDL real para sandbox»; backend y front apuntan a los objetos reales | SP real, sin modificar: `El registro que intenta cargar ya existe para el producto <producto>` |
| VIV_015 | **YA EXISTE** (`TBL_VIV_COSTO_RIESGO`, `ADMMPP.VW_VIV_COSTO_RIESGO`) | Réplica (`28_...`) | SP real, S0 v2: `...llave Segmento=..., Línea=..., Plazo=..., Monto=..., Score=..., Subrogación=..., Estado=...` |
| VIV_016 | **YA EXISTE** (`TBL_VIV_COSTO_RIESGO_PI`, `ADMMPP.VW_VIV_COSTO_RIESGO_PI`) | Réplica (`29_...`) | SP real: en archivo `El archivo contiene registros duplicados por Segmento, Línea, Rango monto, Rango PI, Subrogación y Estado garantía.`; contra la tabla `Uno o más registros ya existen para la llave funcional definida.` |
| VIV_019 | Nuevo | `TBL_VIV_OTROS_ING_EGR`, `VW_VIV_OTROS_ING_EGR`, `SP_MERGE_VIV_OTROS_ING_EGR` (14 pasos), auditoría `TBL_VIV_AUD_OTROS_ING_EGR` | S0 v2: `El registro que intenta cargar ya existe para la llave <Campo>=<valor>, ...` (CONCAT sobre el primer duplicado; mismo mensaje en archivo y contra tabla) |
| VIV_021 | Nuevo | `TBL_VIV_RENTAB_OBJ`, `VW_VIV_RENTAB_OBJ`, `SP_MERGE_VIV_RENTAB_OBJ`, `TBL_VIV_AUDITORIA_RENTAB_OBJ` | S0 v2 |
| VIV_022 | Nuevo | `TBL_VIV_AJU_CUMPLMNT_RO`, `VW_VIV_AJU_CUMPLMNT_RO`, `SP_MERGE_VIV_AJU_CUMPLMNT_RO`, `TBL_VIV_AUD_AJU_CUMPLMNT_RO` | S0 v2 |

- Eliminados por existir ya en el banco: `22_viv_016.sql`, `23_viv_015.sql`, `26_viv_014.sql` (tablas, vistas, SP y auditoría nuevos de VIV_014/015/016), SP de rechazo de todos.
- Auditoría: la escribe el repositorio (`TBL_CONFIG_AUDITORIA_PARAMETROS` es la real, DDL no disponible). Para 014/015/016 el sandbox usa una sola tabla `ADMMPP.TBL_VIV_AUDITORIA_CARGUES` (columna `STR_PARAMETRO`), solo sandbox.
- Catálogos reales (réplicas con los mismos nombres): `TBL_PRODUCTOS` (`STR_DESCRIPCION`), `TBL_TIPO_TASA_GEN` (`STR_DSCRP_TIPO`), `TBL_PRODUCTO_PLAZOS` (`NUM_PLAZO`, separado por `;`), `TBL_VIV_ESTADOS_GARANTIAS`. Reemplazan a los catálogos inventados `TBL_VIV_TIPOS_TASA`, `TBL_VIV_ESTADOS_GARANTIA`, `TBL_VIV_PRODUCTO_PLAZOS` de la Ola 2.
- Backend: el repositorio llama al SP con `@items_json`/`@truncate` e interpreta `ok/message` (`merge`); el caso de uso solo valida la estructura del Excel y da formato a las celdas (porcentaje como `12.5%`); tipos, rangos, catálogos y duplicados son del SP. El doble en memoria (`in_memory_sp_merge.py`) reproduce los pasos y los mensajes. El contrato vive en `SP_SPEC` (`sp_spec.py`), del que salen el doble y el SQL generado.
- Front: sin cambios (usa los atributos de la API). El sandbox muestra el mensaje del SP; ya no hay `fila` en esos errores.
- Fuera del patrón de carga: `SP_CRUD_VIV_FACTOR_AJUSTE_FTP` (edición de un registro de VIV_014, `30_propuesta_sp_edicion_viv_014.sql`) es una PROPUESTA de SP nuevo (la BD real solo tiene el MERGE para 014); no es carga masiva, por eso no sigue los 14 pasos. VIV_018 (OPEX) se alinea en su propia rama del piloto.
- No verificable sin SQL Server: que el T-SQL compile y corra; nombres de columnas de las vistas de 015/016, propiedades JSON de sus SP reales y claves/PK de las réplicas (supuestos, ver `SUPUESTOS_OLA2.md`).

### Nombres SQL (todos <= 30 caracteres, verificado por `tests/test_sql_names.py`)
Ver la tabla anterior. Columnas con prefijo de tipo (STR_, NUM_, DTM_, BLN_); los objetos reales de 014/015/016 conservan sus nombres.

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
| Backend | `CONFIG_JSON_COR_PI_VIVIENDA` (7 columnas), `risk_cost_pi.py` / `corpi_repository.py` reales: añadir Línea, Subrogación y Estado_garantía o usar los propios de Vivienda, `VIEWS_BY_PARAM_TYPE` → `ADMMPP.VW_VIV_COSTO_RIESGO_PI`; porcentaje y booleano ya cubiertos por el motor | `RiskCostPiHomeLoan*` | Verificado en memoria |
| SQL | `TBL_VIV_COSTO_RIESGO_PI` (llave de 6 campos con DECIMAL y BIT, CHECK 0..1), `ADMMPP.VW_VIV_COSTO_RIESGO_PI` (`SUBROGACION DESC` = Sí primero), `SP_MERGE real (sin cambios)`. Se dejan `SP_MERGE_COSTOS_RIESGO_PI` / `VW_COSTOS_RIESGO_PI` (LI) sin tocar | `db/sql/20_ y 29_replica_real_*.sql` (réplica) | No ejecutado |

Cobertura de CA: CA1 último cargue; CA2 llave de 6 campos; CA3 mensaje S0 con la llave; CA4 10 por página y filtros por los campos de la llave;
CA5 orden; CA6 reemplazo total y estructura (ignora columnas extra); CA7 sin edición ni borrado.

## VIV_015 CoR por Score Vivienda (`cor_score_vivienda`)
| Capa | Archivo real y cambio | Sandbox | Validación |
| --- | --- | --- | --- |
| Front | `parameter-definitions.config.ts`: entrada `COR_SCORE_VIVIENDA_DEFINITION` (`table`, `supportsFileUpload`, `readOnly`, 8 `excelColumns`, `sortFields` de S015-1) | `front/parameter-definitions.cor-score-vivienda.snippet.ts` | No compilado |
| Backend | `CONFIG_JSON_COR_SCORE_VIVIENDA` (8 columnas), `risk_cost.py` / `cor_repository.py` / `load_cor_params_use_case.py` reales: columnas nuevas de Vivienda, `VIEWS_BY_PARAM_TYPE` → `ADMMPP.VW_VIV_COSTO_RIESGO` | `RiskCostHomeLoan*` | Verificado en memoria |
| SQL | `TBL_VIV_COSTO_RIESGO` (llave de 7 campos; CHECK plazo y score 0..1000, monto ≥ 0, CoR 0..1), `ADMMPP.VW_VIV_COSTO_RIESGO` (orden S015-1), `SP_MERGE real (sin cambios)`. `SP_MERGE_COSTOS_RIESGO`/`VW_COSTOS_RIESGO` (LI) quedan intactos | `db/sql/20_ y 28_replica_real_*.sql` (réplica) | No ejecutado |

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
| SQL | `TBL_VIV_FACTOR_AJUSTE_FTP` y `SP_MERGE_VIV_FACTOR_AJUSTE_FTP` YA EXISTEN (réplica sandbox); propuesta `SP_CRUD_VIV_FACTOR_AJUSTE_FTP` (edición de un registro existente, error 50020 si no existe, auditoría `EDICION` con valor anterior y nuevo). `SP_CRUD_*` es la familia real de edición | `db/sql/20_ y 27_replica_real_*.sql` (réplica) y `30_propuesta_*.sql` | No ejecutado |

Cobertura de CA: CA1 última actualización (cargue o edición); CA2 llave y mensaje; CA3 10 por página y filtros por los 3 campos; CA4 orden;
CA5 reemplazo total solo si es exitoso y estructura; CA6 edición manual con las mismas validaciones y trazabilidad.
