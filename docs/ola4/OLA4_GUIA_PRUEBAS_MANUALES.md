# Ola 4 - guía de pruebas manuales (sandbox)

Prerrequisito: `python3 backend/local_runner_ola4.py` y abrir `http://127.0.0.1:8078` (una sección por HU; «Reiniciar sandbox» borra todo).
Excel ficticios en `tests/fixtures/` (regenerar: `python3 tests/fixtures/generate_fixtures_ola4.py`).
Catálogos ficticios: segmentos especiales `SEG_ESPECIAL_FICTICIO_1/2`, segmentos `SEG_FICTICIO_A/B/C`, destinos `DESTINO_FICTICIO_1/2/3`.
Pruebas automáticas: `PYTHONPATH=backend python3 -m unittest discover -s tests -v`.

## TO_114 Tasas segmentos especiales
| # | Caso | Pasos | Resultado esperado |
| --- | --- | --- | --- |
| 114-1 | Cargue válido | Cargar `tasas_segmentos_especiales_valido.xlsx` | «Cargue exitoso: 24 registros»; grilla de 3 páginas (10, 10, 4); usuario y fecha UTC del último cargue; título "Tasas segmentos especiales" |
| 114-2 | Orden | Recorrer la grilla | Ascendente por Segmento especial, Segmento, Destino, Seguro cuota protegida, Seguro vive la vida |
| 114-3 | Filtro mientras se escribe | Escribir `ficticio_2` en Segmento especial; `seg_ficticio_b` en Segmento; combinar | La grilla se filtra con cada tecla (12; 8; combinados). «contiene», sin distinguir mayúsculas |
| 114-4 | Borrado en cada cargue | Tras 114-1 cargar `tasas_segmentos_especiales_segundo_cargue.xlsx` | Pasa de 24 a 3 registros («se eliminaron 24 anteriores») |
| 114-5 | Fuera de catálogo | Cargar `..._fuera_de_catalogo.xlsx` | Rechazado con **un solo mensaje del SP**: `Los siguientes segmentos especiales no se encuentran parametrizados: NO_EXISTE` (primer paso que falla; luego segmentos y destinos); sin fila/columna; la grilla anterior no cambia |
| 114-6 | Columna faltante | Cargar `..._columna_faltante.xlsx` | Rechazado: falta `ESTADO`; nada cambia |
| 114-7 | Solo consulta | Revisar pantalla; `curl -X DELETE http://127.0.0.1:8078/api/get-params` | Sin botones de editar/borrar; el servidor responde 501 |
| 114-8 | Tasa inválida | Excel con tasa `-1` o `abc` | `La tasa especial MV debe ser mayor o igual a 0.` o el mensaje de campos obligatorios y tipos (del SP). La bandera `OLA4_S114_VALIDATE_CATALOGS` ya no existe (la regla vive en el SP) |

## TO_116 Planta comercial
| # | Caso | Pasos | Resultado esperado |
| --- | --- | --- | --- |
| 116-1 | Cargue válido | Cargar `planta_comercial_valida.xlsx` | 12 registros; grilla de 2 páginas (10 y 2); columnas en el orden Código, Usuario, Zona |
| 116-2 | Orden por zona | Revisar la grilla | Ascendente por Zona comercial (ZONA_CENTRO, ZONA_NORTE, ZONA_ORIENTE, ZONA_SUR) |
| 116-3 | Duplicados | Con 116-1 cargado, cargar `planta_comercial_duplicados.xlsx` | Rechazado completo con **un solo mensaje, el real del SP existente**: `El archivo contiene códigos comerciales duplicados.` (sin llave ni filas); la grilla del caso 116-1 no cambia |
| 116-4 | Sin distinguir mayúsculas ni espacios | Excel con `COM001` y `com 001` | Rechazado como duplicado (mismo mensaje) |
| 116-5 | Columna faltante | Cargar `planta_comercial_columna_faltante.xlsx` | Rechazado: falta `ZONA COMERCIAL` |
| 116-6 | Campo vacío | Excel con la Zona comercial vacía | `Verifique los campos obligatorios: Código del comercial, Usuario comercial originador y Zona comercial.` (del SP). Las banderas `OLA4_S116_*` ya no existen (la regla vive en el SP) |

## TO_117 Descarga del histórico
El sandbox arranca con histórico **ficticio** (7 cargues por parámetro y producto, 2026; `pi_max_value` y `min_rate_padlock` con LI y Vivienda; incluye
cargues cerca de la medianoche UTC). Parámetros: `usury_rate` etc. Rol sandbox por defecto: `Administrador Pricing Personas`.
| # | Caso | Pasos | Resultado esperado |
| --- | --- | --- | --- |
| 117-1 | Descarga válida | Parámetro «Valor PI máxima», 01/01/2026 a 31/12/2026, «Descargar Excel» | Se descarga `historico_pi_max_value_2026-01-01_2026-12-31.xlsx`: columnas Producto, Usuario que hizo el cargue, Fecha de cargue, Valor cargado; 14 filas (LI y Vivienda), la más reciente primero |
| 117-2 | Parámetro de un solo producto | «Tasa de usura», mismo rango | 7 filas, todas Libre Inversión |
| 117-3 | Rango obligatorio | Dejar una o ambas fechas vacías | Mensaje de error «La fecha ... es obligatoria»; no se descarga nada |
| 117-4 | Fin menor que inicio | Desde 02/05/2026, hasta 01/05/2026 | Error «La fecha fin debe ser mayor o igual a la fecha inicial» |
| 117-5 | Mismo día y día actual | Desde = hasta = una fecha con datos; y desde = hasta = hoy | Un día válido; hoy sin datos -> mensaje del caso 117-6 |
| 117-6 | Sin datos | Rango 01/01/2020 a 31/01/2020 | «Sin información para el rango seleccionado»; no se genera archivo |
| 117-7 | Máximo 12 meses | 01/01/2026 a 31/12/2026 (válido); 01/01/2026 a 01/01/2027 | El segundo muestra «El rango maximo permitido es de 12 meses» (S117-5, por confirmar) |
| 117-8 | Hora de Colombia | `usury_rate`, 01/03/2026 a 01/03/2026 | 1 fila con fecha `2026-03-01 22:30:00` (cargue de las 03:30 UTC del 02/03) |
| 117-9 | Rol | Cambiar el campo Rol a `Analista` | Error «Solo el rol Administrador Pricing Personas puede descargar el historico» (403 por HTTP) |
| 117-10 | Por HTTP | `curl -H "X-Rol: Administrador Pricing Personas" -o h.xlsx "http://127.0.0.1:8078/api/get-audit?paramType=pi_max_value&fechaInicio=2026-01-01&fechaFin=2026-12-31"` | Excel descargado (el tipo `application/vnd.openxmlformats-officedocument.spreadsheetml.sheet`) |

## Pruebas que requieren al banco (no se pueden hacer aquí)
Ejecutar `db/sql_ola4/*.sql` y `SP_MERGE_SEGMENTOS_ESPECIALES` real en SQL Server; compilar el cambio Angular en el módulo real; catálogos
reales; autenticación/roles reales (Azure AD/APIM); las 5 tablas reales y `get-audit` (¿conservan historial?); volúmenes.
