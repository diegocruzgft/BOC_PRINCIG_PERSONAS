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
