# BOC_PRINCIG_PERSONAS - HU VIV_018 Parámetro OPEX Vivienda (piloto, SF-216)

> **Versión SANDBOX.** El código real del banco (`load_opex_params_use_case.py`, `parameter-definitions.config.ts`,
> `TBL/VW_TASAS_OPEX`, `SP_MERGE_TASAS_OPEX`) **no está disponible**: todo lo de este repositorio es código propio de la
> fábrica construido desde el patrón descrito en Kora. Rama: `feature/SF-216-181226` (refactor a estándares MPP). Datos 100 % ficticios, sin secretos.

## Qué hay
| Carpeta | Contenido | ¿Se ejecutó aquí? |
| --- | --- | --- |
| `db/sql/` | Esquemas ADMMPP/ADMMPP_PR, tablas de apoyo, `TBL_VIV_TASAS_OPEX`, `VW_VIV_TASAS_OPEX`, `SP_MERGE_VIV_TASAS_OPEX` (patrón del SP real, 14 pasos), réplica sandbox de `TBL_PRODUCTOS`/`TBL_PRODUCTO_PLAZOS`; sin auditoría de OPEX (la HU no la exige) | **No** (no hay SQL Server) |
| `backend/` (`api/`, `application/use_cases/`, `domain/entities/parameters_home_loan/`, `infrastructure/repositories/`, `utils/`, `config.py`) | Capas MPP: controlador y blueprint -> casos de uso (reglas de negocio) -> repositorio (SQL Server; doble en memoria para pruebas) -> entidades de dominio | Sí (memoria); SQL **no** |
| `backend/function_app.py` + `backend/api/viv_opex_blueprint.py` | Azure Functions v2 con blueprint (`get-params`, `load-params`) | **No** (no hay Core Tools) |
| `backend/local_runner.py` | Mismos 3 endpoints con `http.server` + sirve la pantalla del sandbox | Sí |
| `front/*.snippet.ts` | Entrada Angular real (**no compilada**) | No |
| `front/sandbox/` | Pantalla HTML+JS del sandbox (**no es el módulo real**) | Sintaxis JS verificada; flujo por HTTP verificado |
| `tests/` | 161 pruebas `unittest`, generador y 6 Excel de prueba | Sí |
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

## Ola 4 (rama `feature/SF-216-171226-ola4`): mejoras TO_114, TO_116 y TO_117 (HU construidas: las 3)
Mejoras a parámetros existentes, construidas sobre el sandbox (el código real no está aquí). Código en las capas MPP de `backend/` (`api/parameters_administration_controller.py`, `application/use_cases/`, `domain/entities/parameters_administration/`, `infrastructure/repositories/`), SQL en
`db/sql_ola4/` (**no ejecutado**), snippets de front en `front/ola4/` (**no compilados**), pantalla en `front/sandbox_ola4/`.
```bash
python3 backend/local_runner_ola4.py            # http://127.0.0.1:8078
python3 -m unittest discover -s tests           # piloto + Ola 4
python3 tests/fixtures/generate_fixtures_ola4.py
```
Docs: `docs/ola4/OLA4_CAMBIOS_POR_CAPA.md` (qué cambiar en cada archivo real, supuestos, preguntas abiertas) y `docs/ola4/OLA4_GUIA_PRUEBAS_MANUALES.md`.
Banderas de supuestos por confirmar: `backend/config.py` (funciones `s114_*`, `s116_*`, `s117_*`).
