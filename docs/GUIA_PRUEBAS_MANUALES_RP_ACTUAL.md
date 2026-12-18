# Guía de pruebas manuales - HU VIV_020 RP Actual Vivienda (sandbox)

Prerrequisito: `python3 backend/local_runner.py` y abrir `http://127.0.0.1:8077/rp_actual.html`. Excel en `tests/fixtures/rp_actual_*.xlsx`
(regenerar con `python3 tests/fixtures/generate_fixtures_rp_actual.py`). Catálogos ficticios: segmentos `SEG_FICTICIO_A/B/C`, líneas
`LINEA_FICTICIA_1/2`, clústeres `CLUSTER_FICTICIO_1/2`, rangos `RANGO_CLUSTER_FICTICIO_A/B`. Entre casos use «Reiniciar sandbox».

| # | Caso | Pasos | Resultado esperado |
| --- | --- | --- | --- |
| 1 | Cargue válido (CA1, CA5) | Cargar `rp_actual_valido.xlsx` | «Cargue exitoso: 36 registros»; 4 páginas (10, 10, 10, 6); usuario y fecha/hora UTC arriba |
| 2 | Orden (CA4) | Recorrer las páginas | Segmento y Línea alfabético; Rango inferior numérico ascendente (-20, -15, ... , 20) |
| 3 | Filtros (CA3) | Clúster `cluster_ficticio_1` (18); Rango clúster `_B` (18); Segmento `A` + Línea `1` + Clúster `2` + Rango `_A` (2) | Texto = «contiene» sin distinguir mayúsculas |
| 4 | Duplicado (CA2, S0) | Cargar `rp_actual_duplicados.xlsx` | Rechazado con un solo mensaje (sin fila): `El registro que intenta cargar ya existe para la llave Segmento=<seg>, Línea=<línea>, Rango inferior RP actual=<n>, Clúster=<c>, Rango clúster=<rc>`; la grilla no cambia |
| 5 | Escala repetida (CA7, S020-2) | Cargar `rp_actual_escala_repetida.xlsx` | Rechazado, fila 4: Rango inferior 10 se repite en el mismo Clúster y Rango_cluster (filas 2 y 4). La fila 5 (mismo rango, otro clúster) es válida |
| 6 | Ponderación (S020-3) | Cargar `rp_actual_ponderacion.xlsx` | Rechazadas las filas 2 (suma 90) y 4 (suma 100,0002); la fila 3 (100,0001) está dentro de la tolerancia |
| 7 | Rangos (S020-5) | Cargar `rp_actual_fuera_de_rango.xlsx` | Un solo mensaje del SP, el primer paso que falla: `El rango inferior de RP actual debe estar entre -9999999999% y 100%.` (sin fila). Los demás valores fuera de rango (piso, techo, ponderación, decimales) salen uno a uno al corregir el anterior; -9999999999 es válido |
| 8 | Columna faltante / duplicada / adicional | `rp_actual_columna_faltante.xlsx`, `_duplicada.xlsx`, `_adicional.xlsx` | Rechazo de «Falta la columna…», rechazo de «columna duplicada»; la adicional carga 5 registros e ignora `Comentario` |
| 9 | Reemplazo total | Tras el caso 1 cargar la adicional | De 36 a 5 registros |
| 10 | Solo Excel (S020-1) | Revisar la pantalla; `curl -X DELETE http://127.0.0.1:8077/api/get-params` | Sin botones de editar/borrar; el servidor responde 501 |
| 11 | Auditoría | `curl "http://127.0.0.1:8077/api/get-audit?paramType=rp_actual_vivienda"` | Un registro por cargue, el más reciente primero |
| 12 | Piloto intacto | `curl "http://127.0.0.1:8077/api/get-params?paramType=opex_vivienda"` | Los datos de OPEX no cambian al cargar RP Actual |
| 13 | Validaciones por confirmar | Arrancar con `RP_ACTUAL_FLAGS_JSON='{"escala_estricta":false}'` y repetir el caso 5; con `'{"validar_piso_le_techo":true}'` cargar un Excel con Piso > Techo | Caso 5 carga sin error; Piso > Techo se rechaza (`PISO_MAYOR_TECHO`). Por defecto este último no se rechaza |

## Pruebas que requieren al banco (no se pueden hacer aquí)
Ejecutar `db/sql/20..24_*.sql` (tablas `TBL_VIV_TASAS_RENTAB_POND_ACT`, `TBL_VIV_AUD_TASAS_RNTB_PND_CT`) en SQL Server y probar `ADMMPP_PR.SP_MERGE_VIV_TASAS_RNTB_PND_CT` (14 pasos, `@truncate` 0 y 1, salida `ok/message`; las banderas S020-2/S020-3/S020-6 las aplica el caso de uso); correr `function_app.py` con Core Tools;
compilar la entrada Angular; autenticación/roles; volúmenes.

Pruebas automáticas: `python3 -m unittest discover -s tests -v` (87 pruebas en esta rama, incluida la guarda de texto del SP).
