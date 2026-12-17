# HU TO_100 Administración de la tabla de estamentos (sandbox, SF-216, Ola 3)

Rama `feature/SF-216-171226-ola3`. Tabla administrable nueva (CRUD en pantalla, sin cargue de archivo), producto Libre Inversión.
Estado de cada afirmación: **VERIFICADO** = ejecutado aquí; **ESCRITO, NO EJECUTADO** = revisado a mano, sin entorno para correrlo.
Los supuestos S0, S100-1 a S100-4 son **de trabajo, pendientes de validar con el negocio** (Wilson Moreno).

## Qué se construyó (sandbox) y qué cambio iría en el código real
| Capa | Archivo del sandbox | Cambio en el archivo real del banco (no disponible aquí) | Validación |
| --- | --- | --- | --- |
| SQL | `db/sql/10_tbl_auditoria_admin_tablas.sql` | Ninguna tabla nueva: el SP inserta en la auditoría estándar `TBL_CONFIG_AUDITORIA_PARAMETROS` (S100-3) con sus columnas reales; la del sandbox es **estructura propuesta** | ESCRITO, NO EJECUTADO |
| SQL | `db/sql/11_tbl_estamentos.sql` | Crear `ADMMPP.TBL_ESTAMENTOS` (ID_ESTAMENTOS identidad, DESCRIPCION VARCHAR(100), índice único sobre la descripción sin espacios con colación CI). Las dos tablas de aprobación del sandbox son **ficticias**: en el banco ya existen | ESCRITO, NO EJECUTADO |
| SQL | `12_vw_estamentos.sql`, `13_sp_crud_estamentos.sql` | Crear `VW_ESTAMENTOS` y `ADMMPP_PR.SP_CRUD_ESTAMENTOS` (`@ACCION` C/U/D en una transacción con auditoría y bloqueo de uso en D). Si el banco hereda la convención de los SP_CRUD existentes, adaptar firma y códigos de error a la de ellos | ESCRITO, NO EJECUTADO |
| Backend | `backend/mpp_admin/` (`config.py` con `TableSpec` y banderas, `domain.py`, `use_cases.py`, `ports.py`, `handlers.py`, adaptadores) | Registrar `estamentos` en `application/registry/param_types_registry.py` con un caso de uso de `parameters_administration` (base `base_dto_crud_use_case`), su DTO (`descripcion`) y el `SP_CRUD_ESTAMENTOS`; agregar la vista/catálogo a `VIEWS_BY_PARAM_TYPE_CATALOGS` para que la consuman los parámetros de tasa óptima; el bloqueo de eliminación y la unicidad viven en el SP | Casos de uso y endpoints: **VERIFICADO**. Adaptador SQL y `function_app.py`: ESCRITOS, NO EJECUTADOS |
| Front | `front/parameter-definitions.estamentos.snippet.ts` | Pegar la entrada en `administration/config/parameter-definitions.config.ts` (`viewType 'table'`, `editButton`, `deleteButton`, sin `supportsFileUpload`); el servicio `personalParameters.service.ts` ya trae save/update/delete | Snippet: NO COMPILADO |
| Front (sandbox) | `front/sandbox/admin.html`, `admin.js` | No aplica (pantalla propia del sandbox) | Sintaxis JS con `node --check` si está disponible (ver informe); flujo por HTTP verificado; **no se abrió en navegador** |
| Pruebas | `tests/test_admin_estamentos.py`, `tests/admin_support.py` | - | **VERIFICADO** |

## Criterios de la HU y dónde se cubren
Grilla 10 por página y orden por ID ascendente: `list` del repositorio y `VW_ESTAMENTOS`. Búsqueda por Descripción que filtra al
escribir: parámetro `descripcion` (contiene, sin distinguir mayúsculas; bandera `SEARCH_CASE_SENSITIVE`). Crear/actualizar con
Descripción obligatoria (hasta 100): `domain.validate_payload`. Descripción única: repositorio/SP; mensaje literal de la HU (S0).
No eliminar si se usa: S100-2. Log de cada operación exitosa: auditoría (S100-3), los rechazos no se auditan.

## Supuestos y decisiones
| ID | Aplicación |
| --- | --- |
| S0 | Mensaje literal de la HU `el registro que se intenta crear ya se encuentra incluido dentro del parámetro`, solo para Descripción repetida (`config.ESTAMENTOS.dup_message`) |
| S100-1 | El ID es automático y no editable: se ignora el `id` del cuerpo; no hay validación de «ID repetido»; «todos obligatorios» = solo Descripción |
| S100-2 | Antes de eliminar se revisa `TBL_APROB_ESTABLECIMIENTO` y `TBL_APROB_ESTAMENTO_ESPECIALES`; mensaje `No se puede eliminar: el estamento está en uso` (HTTP 409). Bandera `ESTAMENTO_BLOCK_DELETE_IF_IN_USE` |
| S100-3 | Auditoría con usuario, fecha y hora (UTC), operación, valor anterior y nuevo |
| S100-4 | Producto Libre Inversión |
| Interpretación | «Sin distinguir mayúsculas ni espacios» se lee literal: se ignoran todos los espacios (`ABC DE` = `ABCDE`). Bandera `DUP_IGNORE_ALL_SPACES` (`ADMIN_FLAG_DUP_IGNORE_ALL_SPACES=0` para solo recortar y colapsar). El SP del sandbox implementa la lectura literal; con la bandera apagada, el SP también debe cambiarse |

## Preguntas abiertas (no inventadas)
1. ¿Cómo referencian `TBL_APROB_ESTABLECIMIENTO` y `TBL_APROB_ESTAMENTO_ESPECIALES` al estamento: por ID o por texto de la descripción? El sandbox asume `ID_ESTAMENTOS`. Si es por texto, renombrar un estamento en uso rompería la referencia y habría que bloquear o propagar el cambio.
2. ¿Hay más tablas o parámetros de tasa óptima que usen estamentos y deban entrar en la revisión de uso?
3. ¿«Sin distinguir espacios» es ignorar todos los espacios o solo los de los extremos?
4. ¿«Búsqueda sensible a la escritura» significa filtrar mientras se escribe (supuesto) o distinguir mayúsculas?
5. Formato de la auditoría real (`TBL_CONFIG_AUDITORIA_PARAMETROS`), nombre real del `serviceType` y del catálogo.
6. ¿Qué hace la pantalla con los estamentos que hoy ya existen en las tablas de aprobación como texto libre (migración inicial)?

## Guía de pruebas manuales
Prerrequisito: `python3 backend/local_runner.py` y abrir `http://127.0.0.1:8077/admin.html?table=estamentos`. Arranca con 12
estamentos ficticios (`ESTAMENTO FICTICIO A` a `L`); los ID 1, 2 y 3 están «en uso» en las tablas de aprobación ficticias.
| # | Caso | Pasos | Resultado esperado |
| --- | --- | --- | --- |
| 1 | Grilla | Abrir la pantalla | 10 filas, «Página 1 de 2 (12 registros)», orden por ID; «Siguiente» muestra los ID 11 y 12 |
| 2 | Búsqueda | Escribir `ficticio b` | La grilla se filtra al escribir: 1 registro |
| 3 | Crear | Descripción `Pensionado`, Guardar | «Registro creado con ID 13» y aparece en la página 2; el ID no se puede escribir |
| 4 | Duplicado | Crear `  PENSIONADO ` y también `Pen sionado` | Mensaje del backend: `el registro que se intenta crear ya se encuentra incluido dentro del parámetro`; no se crea |
| 5 | Vacío / largo | Guardar vacío; 101 caracteres | Errores de descripción obligatoria / máximo 100 |
| 6 | Editar | Editar ID 13, cambiar a `Pensionado público`, Guardar | «Registro actualizado»; el ID no cambia |
| 7 | Eliminar libre | Eliminar ID 13 | «Registro eliminado»; el ID 13 no se reutiliza al crear otro |
| 8 | Eliminar en uso | Eliminar ID 1, luego ID 3 | `No se puede eliminar: el estamento está en uso`; el registro sigue |
| 9 | Auditoría | Pulsar «Ver auditoría» (o `curl "http://127.0.0.1:8077/api/admin/get-audit?table=estamentos"`) | Una línea por operación exitosa, la más reciente primero, con usuario y valores anterior/nuevo; los rechazos no aparecen |
| 10 | Reinicio | «Reiniciar sandbox» | Vuelve a los 12 estamentos de arranque |

## Lo que NO se pudo validar sin el banco
DDL real de las dos tablas de aprobación y de `TBL_CONFIG_AUDITORIA_PARAMETROS`; ejecución de los scripts SQL y del adaptador
pyodbc (sintaxis T-SQL, `THROW`, índice sobre columna calculada, colación, concurrencia); runtime de Azure Functions;
compilación Angular y `ParameterDefinition`/`FieldConfig` reales; autenticación y roles (el usuario sale de `X-Usuario`);
consumo real del catálogo por los parámetros de tasa óptima; validación del negocio de los supuestos.

Pruebas automáticas: `python3 -m unittest discover -s tests -v`.
