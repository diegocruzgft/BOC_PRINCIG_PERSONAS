# Ola 4 (SF-216): mejoras TO_114, TO_116 y TO_117 - cambios por capa

> **SANDBOX.** El código real del banco (`load_commercial_plant_use_case`, `SP_MERGE_SEGMENTOS_ESPECIALES`,
> `VW_DETALLES_SEGMENTOS_ESPEC`, `parameter-definitions.config.ts`, `get-audit`, ...) **no está en el repositorio**. Todo lo de
> `backend/mpp_ola4/`, `db/sql_ola4/`, `front/ola4/` y `front/sandbox_ola4/` es código propio de la fábrica, construido sobre el
> molde (`molde_parametro_pricing`) y el piloto VIV_018. Cada HU indica **qué cambiar en cada archivo real**.
> Estado: **VERIFICADO** = ejecutado aquí (`python3 -m unittest discover -s tests`); **ESCRITO, NO EJECUTADO** = sin entorno.
> Supuestos: Kora > `supuestos_triage_sf216` (**de trabajo, pendientes de validar con el negocio**). Todas las reglas "por confirmar" se
> encienden/apagan en un solo lugar: `backend/mpp_ola4/flags.py` (variables `OLA4_*`, ver `.env.example`).

## Estructura común (sandbox)
`backend/mpp_ola4/`: `config.py` (CONFIG por tipo de parámetro), `flags.py` (banderas), `common.py` (lectura Excel y errores),
`ports.py` + `adapters/in_memory.py` (repositorio), un módulo por HU, `registry.py`, `handlers.py`; `backend/local_runner_ola4.py`
(`python3 backend/local_runner_ola4.py`, puerto 8078, sirve `front/sandbox_ola4/`). No se escribió adaptador SQL de Python (no hay forma
de ejecutarlo); el SQL del sandbox está en `db/sql_ola4/` (**no ejecutado**).

---
## TO_114 Tasas segmentos especiales

### Construido (sandbox)
| Criterio | Dónde | Estado |
| --- | --- | --- |
| 1 Renombrar a "Tasas segmentos especiales" | `config.PARAMS['special_segments']['name']`, snippet front | VERIFICADO (nombre en `get-params`); front NO COMPILADO |
| 2 Borrar todo en cada cargue, todo o nada | `LoadSpecialSegmentsUseCase` + `replace_all` (atómico); `SP_MERGE_TASAS_SEG_ESPECIALES` (`DELETE` total + `INSERT` en una transacción) | Python VERIFICADO; SQL ESCRITO, NO EJECUTADO |
| 3 Grilla de solo consulta, 10 por página | `GetSpecialSegmentsUseCase`, `get-params`; no hay endpoints de edición/borrado | VERIFICADO |
| 4 Orden y filtro por Segmento especial, Segmento, Destino, Seguro cuota protegida, Seguro vive la vida | `sort_fields` / `filter_fields` en `config.py` (orden ascendente; filtro "contiene" sin distinguir mayúsculas); pantalla sandbox filtra mientras se escribe | Backend VERIFICADO; pantalla: sintaxis JS (`node --check`), no abierta en navegador |
| 5 Relación con catálogos | Segmento especial, Segmento y Destino contra `special_segments_admin`, `segments_catalog`, `destinations_catalog` (leídos del repositorio, no listas fijas) | VERIFICADO con catálogos ficticios (S114-3, **POR CONFIRMAR**; bandera `OLA4_S114_VALIDATE_CATALOGS`) |

### Qué cambiar en el código real (por archivo)
| Archivo real | Cambio |
| --- | --- |
| `.../personal/config/parameter-definitions.config.ts` (entrada `special_segments`) | `name: 'Tasas segmentos especiales'`; `readOnly: true`; `sortFields` con los 5 campos; filtro por esas 5 columnas; `catalogs: ['special_segments_admin','segments_catalog','destinations_catalog']`. Ver `front/ola4/special_segments.snippet.ts` (la propiedad real de filtro **no se conoce**: confirmar) |
| Menús/títulos del front que usen el nombre anterior | Reemplazar por el nuevo nombre |
| Backend: `CONFIG_JSON_SPECIAL_SEGMENTS` | Sin cambio de columnas (S114-2) |
| Backend: caso de uso de cargue de segmentos especiales | Validar Segmento especial, Segmento y Destino contra los catálogos (`VIEWS_BY_PARAM_TYPE_CATALOGS`) antes de llamar al SP; rechazar el cargue completo con error por fila |
| Backend: `VIEWS_BY_PARAM_TYPE['special_segments']` / `GET_PARAMS_SOURCES` | Garantizar que la vista entregue el orden de los 5 campos y soporte filtro y paginación (10) |
| SQL `ADMMPP_PR.SP_MERGE_SEGMENTOS_ESPECIALES` | Reemplazar el MERGE por **borrado total + inserción en una sola transacción** con `XACT_ABORT`/`ROLLBACK` (modelo: `SP_MERGE_TASAS_SEG_ESPECIALES`). Revalidar catálogos como defensa. **Revisar quién más lee la tabla** (la lógica financiera): el borrado total es el comportamiento pedido |
| SQL `VW_DETALLES_SEGMENTOS_ESPEC` | Comprobar que expone las 5 columnas de orden/filtro; no requiere más cambio |
| Auditoría (`TBL_CONFIG_AUDITORIA_PARAMETROS`, `TBL_CONTROL_CARGAS_ARCHIVOS`) | Sin cambio previsto; confirmar que el borrado total queda auditado |

### Supuestos aplicados
S114-1 (grilla de solo consulta del último cargue), S114-2 (columnas de `CONFIG_JSON_SPECIAL_SEGMENTS`), S114-3 (catálogos; por confirmar), S0 (mensaje de duplicado: **no aplica a TO_114**, ver Q-114-1).
Sin supuesto de la fábrica más allá de la petición: celda vacía = error (el molde trae `skipEmptyCellsValidation`, por defecto se valida), apagable con `OLA4_S114_REQUIRE_ALL_FIELDS=0`.

### Preguntas abiertas (no se inventó nada)
- **Q-114-1** Llave única / duplicados: la HU no define la llave; **no se valida duplicado**. ¿Cuál es la llave?
- **Q-114-2** `TASA ESPECIAL MV`: formato, escala, rango, decimales. Solo se exige número >= 0 y se acepta `1.5` o `1.5%` (sin conversiones).
- **Q-114-3** `SEGURO CUOTA PROTEGIDA`, `SEGURO VIVE LA VIDA`, `FECHA VIGENCIA`, `ESTADO`: valores permitidos y tipos (se guardan tal cual vienen; fecha como texto).
- **Q-114-4** Catálogos: ¿validar de verdad contra tablas administrables (la tabla de la HU dice N/A)? ¿Los 3 catálogos o también Seguros?
- **Q-114-5** Alcance de "relacionar con TO_094..TO_101": solo se validó contra 3 catálogos; ¿hay otros valores dinámicos (seguros, estado)?
- **Q-114-6** ¿Qué pasa con datos vigentes que la lógica financiera esté usando mientras se borran todo y se recarga (ventana)? Se hace en una sola transacción.

### Qué no se pudo validar sin el banco
SQL Server (`OPENJSON`, transacción, colación), `SP_MERGE_SEGMENTOS_ESPECIALES` real y quién lo consume, `ParameterDefinition` real y su propiedad de filtro, compilación Angular, catálogos reales, validación del negocio de S114-3.

---
## TO_116 Planta comercial

### Construido (sandbox)
| Criterio | Dónde | Estado |
| --- | --- | --- |
| 1 No cargar archivos con códigos duplicados | `commercial_plant.validate_file`: compara el Código sin distinguir mayúsculas ni espacios (S116-1, bandera `OLA4_S116_DUP_IGNORE_CASE_AND_SPACES`); si hay un duplicado se **rechaza el cargue completo** (no se carga ninguna fila, la información anterior no cambia), con el mensaje S0 `El registro que intenta cargar ya existe para la llave <Código>` y las filas: `fila` (la repetida) y `filas` (todas las del código, incluida la original) | VERIFICADO (16 pruebas) |
| 2 Orden por Zona comercial ascendente | `sort_fields: ['zona_comercial']` (sin distinguir mayúsculas; estable: empates en orden de cargue); `VW_PLANTA_COMERCIAL` | Python VERIFICADO; SQL NO EJECUTADO |
| Nota: no cambiar el orden de columnas | `valid_columns` y `fields` en el orden CÓDIGO DEL COMERCIAL, USUARIO COMERCIAL ORIGINADOR, ZONA COMERCIAL (S116-2); prueba de orden de claves | VERIFICADO |

### Qué cambiar en el código real (por archivo)
| Archivo real | Cambio |
| --- | --- |
| `load_commercial_plant_use_case` (backend) | Antes de invocar `SP_INSERT_PLANTA_COMERCIAL`: normalizar el Código (`recortar`, quitar todos los espacios, `casefold`), agrupar y, si algún grupo tiene más de una fila, **devolver error sin invocar el SP**, con el mensaje S0 y las filas. Referencia: `backend/mpp_ola4/commercial_plant.py` (`dup_key`, `validate_file`). Insertar solo si el archivo entero valida |
| `CONFIG_JSON_COMMERCIAL_PLANT` | Sin cambio (columnas y orden actuales, S116-2) |
| `parameter-definitions.config.ts` (entrada `commercial_plant`) | `sortFields: [{key:'ZONA COMERCIAL', direction:'asc'}]`; **no** tocar columnas. Ver `front/ola4/commercial_plant.snippet.ts` |
| Front: pintado del error del cargue | Mostrar el mensaje y las filas devueltas (forma exacta del componente real: no conocida) |
| SQL `SP_GET_PLANTA_COMERCIAL` (o la vista que use) | `ORDER BY ZONA_COMERCIAL ASC` (más un desempate estable); ver `db/sql_ola4/12_planta_comercial.sql` |
| SQL `SP_INSERT_PLANTA_COMERCIAL` / tabla | Defensa opcional en la base: índice único sobre el Código normalizado (columna calculada persistida de `TBL_PLANTA_COMERCIAL` del sandbox). **Verificar antes** que los datos actuales no tengan duplicados (el índice fallaría al crearse) |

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
| 1 Excel con usuario, fecha de cargue y valor, para los 5 parámetros (Castigo abono a cuenta `penalty_cred_acc`, Tasa usura `usury_rate`, Porcentaje disponibilidad depósitos actuales `currentDeposists_percentageAv`, Valor PI máxima `pi_max_value`, Spread tasa mínima modelo `min_rate_padlock`) | `history.DownloadHistoryUseCase` + `xlsx_out.py`; endpoint `GET /api/download-history`; columnas **Producto** (S117-1), Usuario que hizo el cargue, Fecha de cargue, Valor cargado | VERIFICADO (el .xlsx se relee en las pruebas) |
| 2 Rango obligatorio, fin >= inicio (puede ser hoy), error si es inválido, orden del más reciente al más antiguo | `parse_date`, `validate_range`; `get_values` ordena descendente | VERIFICADO |
| S117-2 hora de Colombia, rango inclusivo | Se convierte a UTC-5 (`OLA4_S117_TZ_OFFSET_HOURS`); pruebas en los bordes 23:59:59 / 00:00:00 | VERIFICADO |
| S117-3 solo rol Administrador Pricing Personas | `Forbidden` -> 403 (rol en cabecera `X-Rol` solo en sandbox; `OLA4_S117_ENFORCE_ROLE`) | VERIFICADO la regla; la **autenticación real no** |
| S117-4 sin datos | 200 con `{"sin_datos":true,"mensaje":"Sin información para el rango seleccionado"}`, sin archivo | VERIFICADO |
| S117-5 máximo 12 meses (**por confirmar**) | `OLA4_S117_MAX_RANGE_MONTHS` (0 = sin límite). Se cuenta por meses calendario inclusivos: 01-01 a 31-12 sí; 01-01 a 01-01 del año siguiente no | VERIFICADO |
| Consulta SQL del histórico | `db/sql_ola4/13_historico_valor_unico.sql` (`AT TIME ZONE 'SA Pacific Standard Time'`) | ESCRITO, NO EJECUTADO |
| Pantalla sandbox | Sección con lista de parámetros, fechas, rol y botón (descarga con `Blob`) | Sintaxis JS; no abierta en navegador |

### Qué cambiar en el código real (por archivo)
| Archivo real | Cambio |
| --- | --- |
| Componente del formulario `single-form` y su plantilla (front) | Selector de fecha inicial y fecha fin (obligatorios) y botón "Descargar histórico", solo para los 5 `serviceType` y solo con el rol Administrador Pricing Personas. Ver `front/ola4/history_download.snippet.ts` |
| `personalParameters.service.ts` (`getPersonalAudit(param, fechaInicio, fechaFin)`) | **Sin cambio de firma** (ya recibe el rango, según Kora). Usarlo para pedir el histórico y exportar con `file-saver` |
| Backend: endpoint `get-audit` y su caso de uso | Confirmar qué devuelve hoy para estos 5 parámetros. Agregar: validar rango (obligatorio, `fin >= inicio`, máximo 12 meses si se confirma), validar rol (Administrador Pricing Personas), filtrar por fecha de cargue **en hora de Colombia, inclusivo**, devolver ordenado de más reciente a más antiguo, y la columna Producto para `pi_max_value` y `min_rate_padlock` (y, por S117-1, también para los otros tres). Referencia: `backend/mpp_ola4/history.py` |
| SQL: `TBL_CASTIGOS_ABONO_CRED`, `TBL_TASAS_USURA`, `TBL_PORCENTAJE_DEPOSITOS_ACT`, `TBL_VALOR_PI_MAX`, `TBL_MODELO_TASAS_CANDADO` | **Verificar que cada tabla conserva historial** (un registro por cargue con usuario, fecha de creación y valor) y no solo el valor vigente; si alguna actualiza en sitio, el histórico se pierde y hay que usar `TBL_CONFIG_AUDITORIA_PARAMETROS`. Comprobar si la fecha se guarda en UTC o en hora local. Referencia de la consulta: `db/sql_ola4/13_historico_valor_unico.sql` |
| Roles / APIM | Habilitar la descarga solo para Administrador Pricing Personas (nombre real del rol/claim: no conocido) |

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
