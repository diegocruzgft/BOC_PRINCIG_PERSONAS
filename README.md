# BOC_PRINCIG_PERSONAS - HU VIV_018 OPEX Vivienda (piloto) + Ola 1: MPP_002, TO_113, TO_115 (SF-216)

> **Versión SANDBOX.** El código real del banco (`load_opex_params_use_case.py`, `parameter-definitions.config.ts`,
> `TBL/VW_TASAS_OPEX`, `SP_MERGE_TASAS_OPEX`) **no está disponible**: todo lo de este repositorio es código propio de la
> fábrica construido desde el patrón descrito en Kora. Rama: `feature/SF-216-181226-ola1` (refactor a estándares MPP + Ola 1). Datos 100 % ficticios, sin secretos.

> **Ola 1:** MPP_002 (paginación 10/30/50, orden y filtro del lado del servidor en `parameters_repository.py` y los `generic_*_repository.py`),
> TO_113 (vista del último cargue del % de depósitos actuales, entidad `currentDepositsPercentageAv`) y TO_115 (Segmento especial: sin Id, orden y filtro por Descripción, solo configuración).
> Supuestos S0, S002-1 a S002-5 pendientes de validar con el negocio. Cambios y preguntas abiertas por HU en `docs/CAMBIOS_POR_CAPA.md`; pruebas manuales en `docs/GUIA_PRUEBAS_MANUALES.md`.
> Tipos nuevos en `get-params`: `currentDeposists_percentageAv`, `special_segments_admin`, `special_segments_catalog`; `save-param` solo sandbox.

## Qué hay
| Carpeta | Contenido | ¿Se ejecutó aquí? |
| --- | --- | --- |
| `db/sql/` | Esquemas ADMMPP/ADMMPP_PR, tablas de apoyo, `TBL_VIV_TASAS_OPEX`, `VW_VIV_TASAS_OPEX`, `SP_MERGE_VIV_TASAS_OPEX`, `SP_GET_VIV_TASAS_OPEX_PAGINADO`, sin auditoría (la HU VIV_018 no la exige), vistas de TO_113 y TO_115 | **No** (no hay SQL Server) |
| `backend/` (`api/`, `application/use_cases/`, `domain/entities/parameters_home_loan/`, `infrastructure/repositories/` (incluye `parameters_repository.py` y los `generic_*_repository.py`), `utils/`, `config.py`) | Capas MPP: controlador y blueprint -> casos de uso (reglas de negocio) -> repositorio (SQL Server; doble en memoria para pruebas) -> entidades de dominio | Sí (memoria); SQL **no** |
| `backend/function_app.py` + `backend/api/viv_opex_blueprint.py` | Azure Functions v2 con blueprint (`get-params`, `load-params`, `save-param`) | **No** (no hay Core Tools) |
| `backend/local_runner.py` | Mismos endpoints (más `save-param`) con `http.server` + sirve la pantalla del sandbox | Sí |
| `front/*.snippet.ts` | Entrada Angular real (**no compilada**) | No |
| `front/sandbox/` | Pantalla HTML+JS del sandbox (**no es el módulo real**) | Sintaxis JS verificada; flujo por HTTP verificado |
| `tests/` | 99 pruebas `unittest`, generador y 6 Excel de prueba | Sí |
| `docs/` | Guía de pruebas manuales, cambios por capa, punto técnico | - |

## Usar el sandbox (solo Python 3 estándar; no instala nada)
```bash
python3 backend/local_runner.py                 # arranca en http://127.0.0.1:8077 (RUNNER_PORT para otro puerto)
# abrir http://127.0.0.1:8077 : cargar tests/fixtures/*.xlsx, filtrar y paginar
PYTHONPATH=backend python3 -m unittest discover -s tests   # pruebas
python3 tests/fixtures/generate_fixtures.py     # regenerar los 6 Excel
```
Reiniciar: botón «Reiniciar sandbox» (o `curl -X POST http://127.0.0.1:8077/sandbox/reset`), o detener y volver a arrancar
(la base en memoria nace vacía y con los catálogos ficticios). Configuración por variables de entorno: ver `.env.example`
(`set -a; source .env; set +a`). Con `SANDBOX_REPOSITORY=sql` el runner usa el adaptador SQL (**no probado**).

Detalles: `docs/GUIA_PRUEBAS_MANUALES.md`, `docs/CAMBIOS_POR_CAPA.md`, `docs/PUNTO_TECNICO_OPEX_VIVIENDA.md`. Pruebas: `PYTHONPATH=backend python3 -m unittest discover -s tests`.
