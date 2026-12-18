# BOC_PRINCIG_PERSONAS - HU VIV_018 Parámetro OPEX Vivienda (piloto, SF-216)

> **Versión SANDBOX.** El código real del banco (`load_opex_params_use_case.py`, `parameter-definitions.config.ts`,
> `TBL/VW_TASAS_OPEX`, `SP_MERGE_TASAS_OPEX`) **no está disponible**: todo lo de este repositorio es código propio de la
> fábrica construido desde el patrón descrito en Kora. Rama: `feature/SF-216-181226` (refactor a estándares MPP). Datos 100 % ficticios, sin secretos.

## Qué hay
| Carpeta | Contenido | ¿Se ejecutó aquí? |
| --- | --- | --- |
| `db/sql/` | Esquemas ADMMPP/ADMMPP_PR, tablas de apoyo, `TBL_VIV_TASAS_OPEX`, `VW_VIV_TASAS_OPEX`, `SP_MERGE_VIV_TASAS_OPEX` (sin auditoría de OPEX: la HU no la exige) | **No** (no hay SQL Server) |
| `backend/` (`api/`, `application/use_cases/`, `domain/entities/parameters_home_loan/`, `infrastructure/repositories/`, `utils/`, `config.py`) | Capas MPP: controlador y blueprint -> casos de uso (reglas de negocio) -> repositorio (SQL Server; doble en memoria para pruebas) -> entidades de dominio | Sí (memoria); SQL **no** |
| `backend/function_app.py` + `backend/api/viv_opex_blueprint.py` | Azure Functions v2 con blueprint (`get-params`, `load-params`; `get-audit` solo RP Actual) | **No** (no hay Core Tools) |
| `backend/local_runner.py` | Mismos 3 endpoints con `http.server` + sirve la pantalla del sandbox | Sí |
| `front/*.snippet.ts` | Entrada Angular real (**no compilada**) | No |
| `front/sandbox/` | Pantalla HTML+JS del sandbox (**no es el módulo real**) | Sintaxis JS verificada; flujo por HTTP verificado |
| `tests/` | 34 pruebas `unittest`, generador y 6 Excel de prueba | Sí |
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

## HU VIV_020 RP Actual Vivienda (Ola 5, rama `feature/SF-216-171226-ola5`)
Segundo tipo de parámetro sobre el mismo molde: `paramType=rp_actual_vivienda` (9 columnas; llave Segmento + Línea + Rango_inferior_RP_actual + Clúster +
Rango_cluster; escala S020-2; ponderación S020-3). Pantalla: `http://127.0.0.1:8077/rp_actual.html`. Las validaciones por confirmar se activan en
`backend/config.py` (`cwp_flags()`, `RP_ACTUAL_FLAGS_JSON`; las aplica el caso de uso, no la base; rangos, catálogos y duplicados S0 v2 los valida el SP alineado al patrón real de 14 pasos). **87 pruebas** `unittest`, 8 Excel ficticios
(`python3 tests/fixtures/generate_fixtures_rp_actual.py`). SQL `db/sql/20..24_*.sql` **no ejecutado**. Detalle: `docs/PUNTO_TECNICO_RP_ACTUAL_VIVIENDA.md`
(modelado, supuestos, reestimación, preguntas abiertas), `docs/CAMBIOS_POR_CAPA_RP_ACTUAL.md`, `docs/GUIA_PRUEBAS_MANUALES_RP_ACTUAL.md`.

**Plantilla de cargue (plantilla_backend_cargue v1, SF-216):** entidades `VivRpActual` (VIV_020) y `VivOpex` (VIV_018), repositorios `Viv*Repository`, casos de uso `LoadViv*UseCase` (columnas desde `ADMMPP.TBL_CONF_GRID`, scripts `db/sql/25_*` y `26_*`). Sustitutos de sandbox en `backend/utils/` y `generic_bulk_repository.py` (el código del equipo no está en este repo). El flujo HTTP del sandbox sigue usando los casos de uso anteriores.
