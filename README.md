# BOC_PRINCIG_PERSONAS - HU VIV_018 Parámetro OPEX Vivienda (piloto, SF-216)

> **Versión SANDBOX.** El código real del banco (`load_opex_params_use_case.py`, `parameter-definitions.config.ts`,
> `TBL/VW_TASAS_OPEX`, `SP_MERGE_TASAS_OPEX`) **no está disponible**: todo lo de este repositorio es código propio de la
> fábrica construido desde el patrón descrito en Kora. Rama: `feature/SF-216-171226`. Datos 100 % ficticios, sin secretos.

## Qué hay
| Carpeta | Contenido | ¿Se ejecutó aquí? |
| --- | --- | --- |
| `db/sql/` | Esquemas ADMMPP/ADMMPP_PR, tablas de apoyo, `TBL_/VW_OPEX_VIVIENDA`, `SP_MERGE_OPEX_VIVIENDA`, auditoría propuesta | **No** (no hay SQL Server) |
| `backend/mpp_opex/` | Caso de uso, validaciones, puerto + adaptador en memoria y SQL (pyodbc), config | Sí (memoria); SQL **no** |
| `backend/function_app.py` | Azure Functions v2 (`get-params`, `load-params`, `get-audit` y, solo VIV_014, `update-param`) | **No** (no hay Core Tools) |
| `backend/local_runner.py` | Mismos 3 endpoints con `http.server` + sirve la pantalla del sandbox | Sí |
| `front/*.snippet.ts` | Entrada Angular real (**no compilada**) | No |
| `front/sandbox/` | Pantalla HTML+JS del sandbox (**no es el módulo real**) | Sintaxis JS verificada; flujo por HTTP verificado |
| `tests/` | Pruebas `unittest` (piloto + Ola 2), generador y Excel de prueba | Sí |
| `tools/` | Generadores de SQL y de snippets Angular desde `specs.py` | Sí (salida revisada a mano) |
| `docs/` | Guía de pruebas manuales, cambios por capa, punto técnico | - |

## Usar el sandbox (solo Python 3 estándar; no instala nada)
```bash
python3 backend/local_runner.py                 # arranca en http://127.0.0.1:8077 (RUNNER_PORT para otro puerto)
# abrir http://127.0.0.1:8077 : cargar tests/fixtures/*.xlsx, filtrar y paginar
python3 -m unittest discover -s tests           # pruebas
python3 tests/fixtures/generate_fixtures.py     # regenerar los 6 Excel
```
Reiniciar: botón «Reiniciar sandbox» (o `curl -X POST http://127.0.0.1:8077/sandbox/reset`), o detener y volver a arrancar
(la base en memoria nace vacía y con los catálogos ficticios). Configuración por variables de entorno: ver `.env.example`
(`set -a; source .env; set +a`). Con `SANDBOX_REPOSITORY=sql` el runner usa el adaptador SQL (**no probado**).

Detalles: `docs/GUIA_PRUEBAS_MANUALES.md`, `docs/CAMBIOS_POR_CAPA.md`, `docs/PUNTO_TECNICO_OPEX_VIVIENDA.md`.

## Ola 2 (SF-216, rama `feature/SF-216-171226-ola2`): parámetros de Vivienda por cargue Excel
Se construyen sobre el sandbox del piloto con un motor genérico guiado por `backend/mpp_opex/specs.py` (un `ParamSpec` por parámetro).
Cada parámetro tiene su propio tipo, tabla, vista y SP (misma decisión de diseño del piloto, pendiente de confirmar). Supuestos y
preguntas abiertas: `docs/SUPUESTOS_OLA2.md`; cambios por capa y por archivo real: `docs/CAMBIOS_POR_CAPA_OLA2.md`; guía manual:
`docs/GUIA_PRUEBAS_MANUALES_OLA2.md`; comparación con Libre Inversión: `docs/PUNTO_TECNICO_OLA2.md`.
Regenerar tras cambiar un spec: `python3 tools/generar_sql.py && python3 tools/generar_snippet_front.py && python3 tests/fixtures/generate_fixtures.py`.

| HU | `paramType` | Excel ficticios (`tests/fixtures/`) | Pruebas |
| --- | --- | --- | --- |
| VIV_022 Cumplimiento RO | `cumplimiento_ro_vivienda` | `cumplimiento_ro_vivienda_*.xlsx` | `tests/test_viv_022_cumplimiento_ro.py` |
| VIV_016 CoR por PI | `cor_pi_vivienda` | `cor_pi_vivienda_*.xlsx` | `tests/test_viv_016_cor_pi.py` |
| VIV_015 CoR por Score | `cor_score_vivienda` | `cor_score_vivienda_*.xlsx` | `tests/test_viv_015_cor_score.py` |
| VIV_019 Otros ingresos y egresos | `otros_ing_egr_vivienda` | `otros_ing_egr_vivienda_*.xlsx` | `tests/test_viv_019_otros_ingresos_egresos.py` |
| VIV_021 RO Vivienda | `ro_vivienda` | `ro_vivienda_*.xlsx` | `tests/test_viv_021_ro_vivienda.py` |
| VIV_014 Factor Ajuste FTP (Excel + edición manual) | `factor_ajuste_ftp_vivienda` | `factor_ajuste_ftp_vivienda_*.xlsx` | `tests/test_viv_014_factor_ajuste_ftp.py` |
