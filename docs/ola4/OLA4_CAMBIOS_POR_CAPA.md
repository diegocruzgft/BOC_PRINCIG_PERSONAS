# Ola 4 (SF-216): mejoras TO_114, TO_116 y TO_117 - cambios por capa

> **SANDBOX.** El código real del banco (`load_commercial_plant_use_case`, `SP_MERGE_SEGMENTOS_ESPECIALES`,
> `VW_DETALLES_SEGMENTOS_ESPEC`, `parameter-definitions.config.ts`, `get-audit`, ...) **no está en el repositorio**. Todo lo de
> las capas de `backend/` (nombradas abajo), `db/sql_ola4/`, `front/ola4/` y `front/sandbox_ola4/` es código propio de la fábrica, construido sobre el
> molde (`molde_parametro_pricing`) y el piloto VIV_018. Cada HU indica **qué cambiar en cada archivo real**.
> Estado: **VERIFICADO** = ejecutado aquí (`python3 -m unittest discover -s tests`); **ESCRITO, NO EJECUTADO** = sin entorno.
> Supuestos: Kora > `supuestos_triage_sf216` (**de trabajo, pendientes de validar con el negocio**). Todas las reglas "por confirmar" se
> encienden/apagan en un solo lugar: `backend/config.py` (funciones `s114_*`, `s116_*`, `s117_*`; variables `OLA4_*`, ver `.env.example`).

## Estructura común (sandbox; estándares MPP del refactor SF-216)
Capas: API (`backend/api/parameters_administration_controller.py`, 3 funciones: `get_params`, `load_params`, `get_audit`) -> Use Case
(`backend/application/use_cases/`) -> Repository (`backend/infrastructure/repositories/`) -> SQL Server; Domain en
`backend/domain/entities/parameters_administration/` (parámetros administrables, no Vivienda). Neutrales: `config.py` (CONFIG_JSON_*,
VIEWS_BY_PARAM_TYPE y banderas), `dependencies.py` (raíz de composición), `utils/parameters_helpers.py` y `utils/xlsx_writer.py`,
`domain/exceptions.py` (`Forbidden`, `InvalidRequest`, `RepositoryError`). `backend/local_runner_ola4.py` (`python3 backend/local_runner_ola4.py`,
puerto 8078, sirve `front/sandbox_ola4/`). El SQL del sandbox está en `db/sql_ola4/` (**no ejecutado**). Los repositorios SQL están
escritos con `pyodbc` (**no ejecutados**); las pruebas usan el doble en memoria de cada repositorio.
Se eliminó el paquete `backend/mpp_ola4/` (puertos, adaptadores, registro: capa extra).

### Nombres SQL (estándar MPP) - ver también `docs/CAMBIOS_POR_CAPA.md`
Esquemas: datos `ADMMPP`, vistas y SP `ADMMPP_PR`. Prefijos `STR_ NUM_ DTM_ BLN_`; todo nombre <= 30. Las tablas de estas HU no son de
Vivienda: sin módulo (`TBL_<PLURAL>`). Detalle OLD -> NEW por HU, más abajo y en el informe de la ola.

### SPs reales existentes: NO se modifican
`SP_MERGE_SEGMENTOS_ESPECIALES` (TO_114) y `SP_INSERT_PLANTA_COMERCIAL` / `SP_GET_PLANTA_COMERCIAL` (TO_116) **no se tocan**. Los SP de
`db/sql_ola4/` son objetos del sandbox con otro nombre. Lo que habría que cambiar en los reales está en la sección
**«PROPUESTA de cambio al SP real (pendiente de aprobación del equipo)»** de cada HU.

---
## TO_114 Tasas segmentos especiales

### Construido (sandbox)
| Criterio | Dónde | Estado |
| --- | --- | --- |
| 1 Renombrar a "Tasas segmentos especiales" | `config.SPECIAL_SEGMENTS_NAME`, snippet front | VERIFICADO (nombre en `get-params`); front NO COMPILADO |
| 2 Borrar todo en cada cargue, todo o nada | `LoadSpecialSegmentsUseCase` + `SpecialSegmentsRepository.replace_all` (atómico); `SP_MERGE_TASAS_SEG_ESPECIALES` (`DELETE` total + `INSERT` en una transacción) | Python VERIFICADO; SQL ESCRITO, NO EJECUTADO |
| 3 Grilla de solo consulta, 10 por página | `GetSpecialSegmentsUseCase`, `SpecialSegmentsRepository.get_all`, `get-params`; no hay endpoints de edición/borrado | VERIFICADO |
| 4 Orden y filtro por Segmento especial, Segmento, Destino, Seguro cuota protegida, Seguro vive la vida | `SPECIAL_SEGMENTS_SORT_FIELDS` en `config.py` aplicado por el repositorio (orden ascendente; filtro "contiene" sin distinguir mayúsculas); pantalla sandbox filtra mientras se escribe | Backend VERIFICADO; pantalla: sintaxis JS (`node --check`), no abierta en navegador |
| 5 Relación con catálogos | Segmento especial, Segmento y Destino contra `special_segments_admin`, `segments_catalog`, `destinations_catalog` (`SpecialSegmentsRepository.get_catalogs`, no listas fijas; la validación es del caso de uso) | VERIFICADO con catálogos ficticios (S114-3, **POR CONFIRMAR**; bandera `OLA4_S114_VALIDATE_CATALOGS`) |

### Qué cambiar en el código real (por archivo)
| Archivo real | Cambio |
| --- | --- |
| `.../personal/config/parameter-definitions.config.ts` (entrada `special_segments`) | `name: 'Tasas segmentos especiales'`; `readOnly: true`; `sortFields` con los 5 campos; filtro por esas 5 columnas; `catalogs: ['special_segments_admin','segments_catalog','destinations_catalog']`. Ver `front/ola4/special_segments.snippet.ts` (la propiedad real de filtro **no se conoce**: confirmar) |
| Menús/títulos del front que usen el nombre anterior | Reemplazar por el nuevo nombre |
| Backend: `CONFIG_JSON_SPECIAL_SEGMENTS` | Sin cambio de columnas (S114-2) |
| Backend: `load_special_segments_use_case.py` y `specialSegments_repository.py` reales | Aquí: `LoadSpecialSegmentsUseCase` (reglas) y `SpecialSegmentsRepository` (datos, nombres reutilizados). En el real: validar Segmento especial, Segmento y Destino contra los catálogos (`VIEWS_BY_PARAM_TYPE_CATALOGS`) antes de llamar al SP; rechazar el cargue completo con error por fila |
| Backend: `VIEWS_BY_PARAM_TYPE['special_segments']` / `GET_PARAMS_SOURCES` | Garantizar que la vista entregue el orden de los 5 campos y soporte filtro y paginación (10) |
| SQL `ADMMPP_PR.SP_MERGE_SEGMENTOS_ESPECIALES` | **NO SE MODIFICA aquí.** Ver «PROPUESTA de cambio al SP real» más abajo |
| SQL `VW_DETALLES_SEGMENTOS_ESPEC` | Comprobar que expone las 5 columnas de orden/filtro; no requiere más cambio |
| Auditoría (`TBL_CONFIG_AUDITORIA_PARAMETROS`, `TBL_CONTROL_CARGAS_ARCHIVOS`) | Sin cambio previsto; confirmar que el borrado total queda auditado |

### PROPUESTA de cambio al SP real (pendiente de aprobación del equipo; NO aplicada)
`ADMMPP_PR.SP_MERGE_SEGMENTOS_ESPECIALES`: hoy hace MERGE (según Kora; el script no está disponible). El criterio 2 (borrar todo en cada
cargue, todo o nada) exige cambiar el MERGE por **borrado total + inserción en una sola transacción** con `XACT_ABORT`/`ROLLBACK`, y
devolver `NUM_REGISTROS_CARGADOS`, `NUM_REGISTROS_REEMPLAZADOS`, `DTM_FECHA_CARGUE`. Modelo ya escrito (sandbox, otro nombre):
`db/sql_ola4/11_tasas_segmentos_especiales.sql` (`ADMMPP_PR.SP_MERGE_TASAS_SEG_ESPECIALES`). Alternativa que NO toca el SP: que
`SpecialSegmentsRepository` borre la tabla antes de llamar al SP actual dentro de la misma transacción (pierde el todo-o-nada si el SP
abre su propia transacción). **Quién más lee la tabla** (lógica financiera): el borrado total es el comportamiento pedido; confirmarlo.
La validación de catálogos queda en el caso de uso, no en el SP (sin defensa duplicada en la base).

### Nombres SQL OLD -> NEW (longitud del nuevo, todos <= 30)
| Tipo | OLD | NEW | len |
| --- | --- | --- | --- |
| Tabla | `ADMMPP.SEGMENTOS_ESPECIALES` | `ADMMPP.TBL_SEGMENTOS_ESPECIALES` | 24 |
| Tabla | `ADMMPP.DESTINOS` | `ADMMPP.TBL_DESTINOS` | 12 |
| Tabla | `ADMMPP.TBL_TASAS_SEG_ESPECIALES` | igual (ya cumplía; sin módulo: no es Vivienda) | 24 |
| Vista | `ADMMPP.VW_TASAS_SEG_ESPECIALES` (TOP 100 PERCENT + ORDER BY) | `ADMMPP_PR.VW_TASAS_SEG_ESPECIALES` (sin TOP ni ORDER BY) | 23 |
| SP | `ADMMPP_PR.SP_MERGE_TASAS_SEG_ESPECIALES` | igual nombre; JSON con columnas físicas, salidas `NUM_REGISTROS_*`/`DTM_FECHA_CARGUE`, sin validar catálogos | 29 |
| Columnas | `SEGMENTO_ESPECIAL, SEGMENTO, DESTINO, SEGURO_CUOTA_PROTEGIDA, SEGURO_VIVE_LA_VIDA, ESTADO, FECHA_VIGENCIA, USUARIO_CARGUE` | `STR_` + mismo nombre (21, 12, 11, 26, 23, 10, 18, 18) | |
| Columnas | `TASA_ESPECIAL_MV` / `FECHA_CARGUE` / `ID` | `NUM_TASA_ESPECIAL_MV` (20) / `DTM_FECHA_CARGUE` (16) / `NUM_ID_TASA_SEG_ESPECIAL` (24) | |
| Columnas catálogos | `ID, NOMBRE, ACTIVO` | `NUM_ID_SEGMENTO_ESPECIAL` (24) / `NUM_ID_DESTINO` (14), `STR_NOMBRE` (10), `BLN_ACTIVO` (10) | |
| Restricciones | `PK_TASAS_SEG_ESP`, `UQ_SEGMENTOS_ESPECIALES`, `DF_SEGESP_ACTIVO`, `PK_DESTINOS`, `UQ_DESTINOS`, `DF_DESTINOS_ACTIVO` | `PK_TASAS_SEG_ESPECIALES` (23), `UQ_SEGMENTOS_ESPECIALES_NOMBRE` (30), `DF_SEGMENTOS_ESPECIALES_ACTIVO` (30), `UQ_DESTINOS_NOMBRE` (18), `DF_DESTINOS_ACTIVO` (18); `PK_SEGMENTOS_ESPECIALES` (23) y `PK_DESTINOS` (11) igual | |
| Tabla nueva (base) | `ADMMPP.TBL_CONTROL_CARGUES` (control de cargues TO_114/TO_116; propuesta, el real es el control existente) | `NUM_ID_CONTROL_CARGUE` (21), `STR_PARAM_TYPE` (14), `DTM_FECHA_HORA` (14), `STR_USUARIO` (11), `STR_RESULTADO` (13), `STR_NOMBRE_ARCHIVO` (18), `NUM_REGISTROS_NUEVOS` (20), `NUM_REGISTROS_ANTERIORES` (24), `STR_DETALLE` (11); `PK_CONTROL_CARGUES`, `DF_CONTROL_CARGUES_FECHA` (24), `CK_CONTROL_CARGUES_RESULTADO` (28) | 19 |

### Supuestos aplicados
S114-1 (grilla de solo consulta del último cargue), S114-2 (columnas de `CONFIG_JSON_SPECIAL_SEGMENTS`), S114-3 (catálogos; por confirmar), S0 (mensaje de duplicado: **no aplica a TO_114**, ver Q-114-1).
Sin supuesto de la fábrica más allá de la petición: celda vacía = error (el molde trae `skipEmptyCellsValidation`, por defecto se valida), apagable con `OLA4_S114_REQUIRE_ALL_FIELDS=0`.

### Preguntas abiertas (no se inventó nada)
- **Q-114-1** Llave única / duplicados: la HU no define la llave; **no se valida duplicado**. ¿Cuál es la llave?
- **Q-114-2** `TASA ESPECIAL MV`: formato, escala, rango, decimales. Solo se exige número >= 0 y se acepta `1.5` o `1.5%` (sin conversiones).
- **Q-114-3** `SEGURO CUOTA PROTEGIDA`, `SEGURO VIVE LA VIDA`, `FECHA VIGENCIA`, `ESTADO`: valores permitidos y tipos (se guardan tal cual vienen; fecha como texto).
- **Q-114-4** Catálogos: ¿validar de verdad contra tablas administrables (la tabla de la HU dice N/A)? ¿Los 3 catálogos o también Seguros?
- **Q-114-5** Alcance de "relacionar con TO_094..TO_101": solo se validó contra 3 catálogos; ¿hay otros valores dinámicos (seguros, estado)?
- **Q-114-7** (nueva) Módulo de la tabla: se asumió sin módulo (`TBL_TASAS_SEG_ESPECIALES`) porque no es Vivienda; confirmar el nombre real de la tabla y su módulo.
- **Q-114-6** ¿Qué pasa con datos vigentes que la lógica financiera esté usando mientras se borran todo y se recarga (ventana)? Se hace en una sola transacción.

### Qué no se pudo validar sin el banco
SQL Server (`OPENJSON`, transacción, colación), `SP_MERGE_SEGMENTOS_ESPECIALES` real y quién lo consume, `ParameterDefinition` real y su propiedad de filtro, compilación Angular, catálogos reales, validación del negocio de S114-3.

---
## TO_116 Planta comercial

### Construido (sandbox)
| Criterio | Dónde | Estado |
| --- | --- | --- |
| 1 No cargar archivos con códigos duplicados | `LoadCommercialPlantUseCase` (`validate_file`, en el caso de uso, no en el repositorio ni en el SP): compara el Código sin distinguir mayúsculas ni espacios (S116-1, bandera `OLA4_S116_DUP_IGNORE_CASE_AND_SPACES`); si hay un duplicado se **rechaza el cargue completo** (no se carga ninguna fila, la información anterior no cambia), con el mensaje S0 `El registro que intenta cargar ya existe para la llave <Código>` y las filas: `fila` (la repetida) y `filas` (todas las del código, incluida la original) | VERIFICADO (16 pruebas) |
| 2 Orden por Zona comercial ascendente | `CommercialPlantRepository.get_all` (`ORDER BY` zona ascendente, desempate por orden de cargue); `ADMMPP_PR.VW_PLANTA_COMERCIAL` sin orden | Python VERIFICADO; SQL NO EJECUTADO |
| Nota: no cambiar el orden de columnas | `CONFIG_JSON_COMMERCIAL_PLANT` y `COMMERCIAL_PLANT_FIELDS` en el orden CÓDIGO DEL COMERCIAL, USUARIO COMERCIAL ORIGINADOR, ZONA COMERCIAL (S116-2); prueba de orden de claves | VERIFICADO |

### Qué cambiar en el código real (por archivo)
| Archivo real | Cambio |
| --- | --- |
| `load_commercial_plant_use_case` (backend) | Antes de invocar `SP_INSERT_PLANTA_COMERCIAL`: normalizar el Código (`recortar`, quitar todos los espacios, `casefold`), agrupar y, si algún grupo tiene más de una fila, **devolver error sin invocar el SP**, con el mensaje S0 y las filas. Referencia: `backend/application/use_cases/load_commercial_plant_use_case.py` (`dup_key`, `validate_file`); repositorio: `commercial_plant_repository.py` (sin reglas de negocio). Insertar solo si el archivo entero valida |
| `CONFIG_JSON_COMMERCIAL_PLANT` | Sin cambio (columnas y orden actuales, S116-2) |
| `parameter-definitions.config.ts` (entrada `commercial_plant`) | `sortFields: [{key:'ZONA COMERCIAL', direction:'asc'}]`; **no** tocar columnas. Ver `front/ola4/commercial_plant.snippet.ts` |
| Front: pintado del error del cargue | Mostrar el mensaje y las filas devueltas (forma exacta del componente real: no conocida) |
| SQL `SP_GET_PLANTA_COMERCIAL` (o la vista que use) | **NO SE MODIFICA aquí.** El orden por zona lo aplica el repositorio; si el real ordena en el SP, ver la PROPUESTA más abajo |
| SQL `SP_INSERT_PLANTA_COMERCIAL` / tabla | **NO SE MODIFICA aquí.** La validación de duplicado va en el caso de uso. Defensa opcional en la base: ver PROPUESTA más abajo |

### PROPUESTA de cambio al SP / tabla reales (pendiente de aprobación del equipo; NO aplicada)
1. `SP_GET_PLANTA_COMERCIAL` (si hoy ordena de otra forma): `ORDER BY ZONA_COMERCIAL ASC` más desempate estable. Solo necesario si el repositorio real no puede
   ordenar por sí mismo. 2. (Opcional) Defensa en la base contra el duplicado: columna calculada persistida del Código normalizado
   (`UPPER(REPLACE(REPLACE(REPLACE(CODIGO,' ',''),CHAR(9),''),CHAR(160),''))`) con índice único en la tabla real; **verificar antes** que los datos actuales no
   tengan duplicados (el índice fallaría al crearse). Se quitó del sandbox porque la validación pedida vive en el caso de uso.
   `SP_INSERT_PLANTA_COMERCIAL` no necesita cambio: solo se invoca si todo el archivo valida.

### Nombres SQL OLD -> NEW (longitud del nuevo, todos <= 30)
| Tipo | OLD | NEW | len |
| --- | --- | --- | --- |
| Tabla | `ADMMPP.TBL_PLANTA_COMERCIAL` | igual (ya cumplía; sin módulo) | 20 |
| Vista | `ADMMPP.VW_PLANTA_COMERCIAL` (TOP 100 PERCENT + ORDER BY) | `ADMMPP_PR.VW_PLANTA_COMERCIAL` (sin TOP ni ORDER BY) | 21 |
| SP | `ADMMPP_PR.SP_MERGE_PLANTA_COMERCIAL` | igual nombre; JSON con columnas físicas, salidas `NUM_REGISTROS_*`/`DTM_FECHA_CARGUE`, sin validar duplicados | 25 |
| Columnas | `ID` / `CODIGO` / `USUARIO_COMERCIAL_ORIGINADOR` / `ZONA_COMERCIAL` | `NUM_ID_PLANTA_COMERCIAL` (23) / `STR_CODIGO` (10) / `STR_USUARIO_COMERCIAL_ORIGINDR` (30: se quitaron las vocales O y A de ORIGINADOR, de derecha a izquierda, porque con el prefijo daba 32) / `STR_ZONA_COMERCIAL` (18) | |
| Columnas | `FECHA_CARGUE` / `USUARIO_CARGUE` | `DTM_FECHA_CARGUE` (16) / `STR_USUARIO_CARGUE` (18) | |
| Columna eliminada | `CODIGO_NORMALIZADO` (calculada) | (propuesta, no en el sandbox) | |
| Restricciones | `PK_PLANTA_COMERCIAL`, `UQ_PLANTA_COMERCIAL_CODIGO` | `PK_PLANTA_COMERCIAL` (19); el UQ se quitó (propuesta) | |

### Supuestos aplicados
S116-1 (duplicado dentro del archivo, sin mayúsculas ni espacios, rechazo total, mensaje S0 con filas), S116-2 (columnas y orden), S116-3 (se mantiene lo ya implementado), S0.
Sin supuesto propio: celda vacía = error (molde: `skipEmptyCellsValidation` apagado por defecto), apagable con `OLA4_S116_REQUIRE_ALL_FIELDS=0`; el Código es siempre obligatorio.

### Preguntas abiertas
- **Q-116-1** Duplicado contra lo ya guardado: no se valida (el cargue reemplaza todo, S116-1). ¿Se requiere también contra la base?
- **Q-116-2** "Sin distinguir espacios": se interpretó como quitar **todos** los espacios (también los internos, `COM 001` = `COM001`). ¿O solo los de los bordes?
- **Q-116-3** Validaciones de TO_090 (texto no está en Kora): no conocidas; no se agregó ninguna. Zona comercial no se valida contra el catálogo "Zonas Comerciales" (no pedido).
- **Q-116-4** Otros campos obligatorios, longitudes y tipo del Código (los códigos numéricos de Excel se guardan como texto, `1001.0` -> `1001`).
- **Q-116-5** Orden de desempate dentro de la misma zona (hoy: orden de cargue).

### Qué no se pudo validar sin el banco
`load_commercial_plant_use_case` y `SP_INSERT/GET_PLANTA_COMERCIAL` reales y su comportamiento actual (reemplazo total o inserción), SQL Server, compilación Angular, volumen de datos reales, validación del negocio de S116-1.

---
## TO_117 Descarga del histórico de parámetros de valor único

### Construido (sandbox)
| Criterio | Dónde | Estado |
| --- | --- | --- |
| 1 Excel con usuario, fecha de cargue y valor, para los 5 parámetros (Castigo abono a cuenta `penalty_cred_acc`, Tasa usura `usury_rate`, Porcentaje disponibilidad depósitos actuales `currentDeposists_percentageAv`, Valor PI máxima `pi_max_value`, Spread tasa mínima modelo `min_rate_padlock`) | `GetAuditUseCase` (get-audit EXISTENTE, extendido) + `utils/xlsx_writer.py`; `GET /api/get-audit?paramType&fechaInicio&fechaFin`; columnas **Producto** (S117-1), Usuario que hizo el cargue, Fecha de cargue, Valor cargado | VERIFICADO (el .xlsx se relee en las pruebas) |
| 2 Rango obligatorio, fin >= inicio (puede ser hoy), error si es inválido, orden del más reciente al más antiguo | `parse_date`, `validate_range` en el caso de uso; `FileLoadControlRepository.get_audit` ordena descendente | VERIFICADO |
| S117-2 hora de Colombia, rango inclusivo | Se convierte a UTC-5 (`OLA4_S117_TZ_OFFSET_HOURS`); pruebas en los bordes 23:59:59 / 00:00:00 | VERIFICADO |
| S117-3 solo rol Administrador Pricing Personas | `Forbidden` -> 403 (rol en cabecera `X-Rol` solo en sandbox; `OLA4_S117_ENFORCE_ROLE`) | VERIFICADO la regla; la **autenticación real no** |
| S117-4 sin datos | 200 con `{"sin_datos":true,"mensaje":"Sin información para el rango seleccionado"}`, sin archivo | VERIFICADO |
| S117-5 máximo 12 meses (**por confirmar**) | `OLA4_S117_MAX_RANGE_MONTHS` (0 = sin límite). Se cuenta por meses calendario inclusivos: 01-01 a 31-12 sí; 01-01 a 01-01 del año siguiente no | VERIFICADO |
| Consulta SQL del histórico | `FileLoadControlRepository.get_audit` (consulta parametrizada sobre `ADMMPP_PR.VW_HIST_VALOR_UNICO`; los límites UTC los calcula el caso de uso desde las fechas de Colombia); `db/sql_ola4/13_historico_valor_unico.sql` | ESCRITO, NO EJECUTADO |
| Pantalla sandbox | Sección con lista de parámetros, fechas, rol y botón (descarga con `Blob`) | Sintaxis JS; no abierta en navegador |

### Qué cambiar en el código real (por archivo)
| Archivo real | Cambio |
| --- | --- |
| Componente del formulario `single-form` y su plantilla (front) | Selector de fecha inicial y fecha fin (obligatorios) y botón "Descargar histórico", solo para los 5 `serviceType` y solo con el rol Administrador Pricing Personas. Ver `front/ola4/history_download.snippet.ts` |
| `personalParameters.service.ts` (`getPersonalAudit(param, fechaInicio, fechaFin)`) | **Sin cambio de firma** (ya recibe el rango, según Kora). Usarlo para pedir el histórico y exportar con `file-saver` |
| Backend: endpoint `get-audit` y su caso de uso | Confirmar qué devuelve hoy para estos 5 parámetros. Agregar: validar rango (obligatorio, `fin >= inicio`, máximo 12 meses si se confirma), validar rol (Administrador Pricing Personas), filtrar por fecha de cargue **en hora de Colombia, inclusivo**, devolver ordenado de más reciente a más antiguo, y la columna Producto para `pi_max_value` y `min_rate_padlock` (y, por S117-1, también para los otros tres). Referencia: `backend/application/use_cases/get_audit_use_case.py`; la consulta, en `file_load_control_repository.py` (`get_audit`, por nombre reutilizado del real). La validación de rango y rol van en el caso de uso, no en el repositorio. **No se creó capa de auditoría nueva** |
| SQL: `TBL_CASTIGOS_ABONO_CRED`, `TBL_TASAS_USURA`, `TBL_PORCENTAJE_DEPOSITOS_ACT`, `TBL_VALOR_PI_MAX`, `TBL_MODELO_TASAS_CANDADO` | **Verificar que cada tabla conserva historial** (un registro por cargue con usuario, fecha de creación y valor) y no solo el valor vigente; si alguna actualiza en sitio, el histórico se pierde y hay que usar `TBL_CONFIG_AUDITORIA_PARAMETROS`. Comprobar si la fecha se guarda en UTC o en hora local. Referencia de la consulta: `FileLoadControlRepository.get_audit` y `db/sql_ola4/13_historico_valor_unico.sql` |
| Roles / APIM | Habilitar la descarga solo para Administrador Pricing Personas (nombre real del rol/claim: no conocido) |

### Cambios a SP y vistas reales
Ninguno aplicado. El sandbox no tiene SP para TO_117 (se quitó `SP_GET_HISTORICO_VALOR_UNICO`, que no existía en el real). Si la consulta real de
`get-audit` está en un SP y no admite el rango de fechas, la PROPUESTA (pendiente de aprobación del equipo, NO aplicada) es agregarle los parámetros
opcionales `@FECHA_DESDE_UTC` y `@FECHA_HASTA_UTC` (`>=` y `<`) sin cambiar su salida actual.

### Contrato: de `download-history` a `get-audit`
La versión anterior de la ola exponía `GET /api/download-history`; era una ruta propia del sandbox. Ahora se reutiliza `get-audit` (la ruta existente) con
`paramType`, `fechaInicio` y `fechaFin`. Los errores siguen igual: 403 por rol, 400 por rango/tipo, 200 sin archivo con mensaje cuando no hay datos.

### Nombres SQL OLD -> NEW (longitud del nuevo, todos <= 30)
| Tipo | OLD | NEW | len |
| --- | --- | --- | --- |
| Tabla (sandbox) | `ADMMPP.TBL_HIST_VALOR_UNICO` | igual (ya cumplía) | 19 |
| Columnas | `ID` / `PARAM_TYPE` / `PRODUCTO` / `USUARIO` / `VALOR` / `FECHA_CARGUE` | `NUM_ID_HIST_VALOR_UNICO` (23) / `STR_PARAM_TYPE` (14) / `STR_PRODUCTO` (12) / `STR_USUARIO` (11) / `NUM_VALOR` (9) / `DTM_FECHA_CARGUE` (16) | |
| Vista | (no existía) | `ADMMPP_PR.VW_HIST_VALOR_UNICO` (sin TOP) | 20 |
| SP | `ADMMPP_PR.SP_GET_HISTORICO_VALOR_UNICO` | eliminado (consulta parametrizada en el repositorio) | |
| Restricción | `PK_HIST_VALOR_UNICO` | igual | 19 |

### Supuestos aplicados
S117-1 (LI y Vivienda; columna Producto), S117-2 (fecha de creación = fecha de cargue, Colombia UTC-5, rango inclusivo), S117-3 (rol), S117-4 (mensaje sin datos), S117-5 (12 meses, por confirmar).
Sin supuesto propio más allá de la petición: formato de fecha del filtro `AAAA-MM-DD`; fecha del Excel `AAAA-MM-DD hh:mm:ss`; sin límite de fecha futura.

### Preguntas abiertas
- **Q-117-1** ¿Estas 5 tablas conservan historial por cargue? (decide si se puede construir el histórico sin tocar el guardado).
- **Q-117-2** Columnas reales de usuario, fecha de creación y valor en cada tabla; si la fecha está en UTC o en hora local.
- **Q-117-3** Rol: nombre exacto en el token/APIM; qué debe responder a otros roles (403 en el sandbox) y si además se oculta el botón.
- **Q-117-4** Para los parámetros que existen solo para Libre Inversión (Castigo abono, Tasa usura, % disponibilidad) ¿se muestra la columna Producto igual? (S117-1: sí).
- **Q-117-5** Límite de 12 meses: ¿contado inclusivo (como aquí) o con otra regla? ¿Fechas futuras permitidas?
- **Q-117-6** ¿El Excel se arma en el backend (como en el sandbox) o en el front con la librería actual?
- **Q-117-7** Formato de la fecha de cargue en el Excel y del valor (decimales, % o fracción) para cada parámetro.
- **Q-117-8** El rechazo por rol y por rango, ¿debe quedar auditado en `TBL_CONFIG_AUDITORIA_PARAMETROS`?

### Qué no se pudo validar sin el banco
Estructura real de las 5 tablas y `get-audit`; zona horaria de los datos reales; SQL Server (`AT TIME ZONE`); roles reales (Azure AD/APIM); compilación Angular y `file-saver` en el módulo real; volumen del histórico; validación del negocio de S117-5.
