# Guía de pruebas manuales - HU VIV_018 OPEX Vivienda (sandbox)

Prerrequisito: `python3 backend/local_runner.py` y abrir `http://127.0.0.1:8077`. Los Excel están en `tests/fixtures/`
(datos ficticios). El SP valida (la pantalla muestra el mensaje que devuelve, sin número de fila). Catálogos ficticios: segmentos `SEG_FICTICIO_A/B/C`, líneas `LINEA_FICTICIA_1/2`, plazos 60/120/180/240.
Entre casos, use «Reiniciar sandbox» si necesita partir de vacío. Formato de la tabla: paso → resultado esperado.

| # | Caso | Pasos | Resultado esperado |
| --- | --- | --- | --- |
| 1 | Cargue válido (CA1, CA5) | Cargar `opex_vivienda_valido.xlsx` | «Cargue exitoso: 36 registros»; la grilla muestra 36 registros en 4 páginas; arriba aparecen usuario y fecha/hora UTC del cargue |
| 2 | Paginación y orden (CA3, CA4) | Recorrer las 4 páginas | 10, 10, 10 y 6 filas; orden Segmento, Línea (alfabético), plazo y monto (numérico) ascendente; primera fila `SEG_FICTICIO_A / LINEA_FICTICIA_1 / 60 / 0` |
| 3 | Filtros (CA3) | Filtrar por segmento `seg_ficticio_b` (12), línea `fict` (36), plazo `120` (12), monto `50000000` (18), y combinados | Totales entre paréntesis; texto = «contiene» sin distinguir mayúsculas; numéricos = igualdad exacta |
| 4 | Duplicado (CA2) | Cargar `opex_vivienda_duplicados.xlsx` | Rechazado; mensaje S0 v2 `El registro que intenta cargar ya existe para la llave Segmento=<seg>, Línea=<línea>, Rango plazo inferior=<plazo>, Rango monto inferior=<monto>`; la grilla del caso 1 no cambia |
| 5 | Columna faltante | Cargar `opex_vivienda_columna_faltante.xlsx` | Rechazado: «Falta la columna obligatoria 'OPEX_EA'»; nada cambia |
| 6 | Columna adicional | Cargar `opex_vivienda_columna_adicional.xlsx` | Exitoso (5 registros); la columna `Comentario` se ignora; reemplaza los 36 anteriores |
| 7 | Fuera de rango | Cargar `opex_vivienda_fuera_de_rango.xlsx` | Rechazado con UN mensaje (el del primer paso del SP que falla): el valor 'abc' es error de tipo (paso 4) y gana a los rangos (OPEX 101, monto -5, paso 5); nada cambia |
| 8 | Columna duplicada | Cargar `opex_vivienda_columna_duplicada.xlsx` | Rechazado: «La columna 'OPEX_EA' está duplicada» |
| 9 | Reemplazo total (CA5) | Tras el caso 1, cargar el del caso 6 | La grilla pasa de 36 a 5 registros; usuario/fecha cambian |
| 10 | Solo consulta (CA6) | Revisar la pantalla; `curl -X DELETE http://127.0.0.1:8077/api/get-params` | No hay botones de editar/borrar; el servidor responde 501 |
| 11 | Sin auditoría | `curl -i "http://127.0.0.1:8077/api/get-audit?paramType=opex_vivienda"` | 404: la HU no exige auditar el cargue (el último cargue de la grilla sale de la tabla) |
| 12 | Catálogo contra repositorio | Excel con segmento `NO_EXISTE` | Rechazado «Los siguientes segmentos no se encuentran parametrizados: NO_EXISTE» (lo devuelve el SP; tabla `TBL_SEGMENTOS`) |

## Pruebas que requieren al banco (no se pueden hacer aquí)
Ejecutar `db/sql/*.sql` en SQL Server (la replica de `TBL_PRODUCTOS` y `TBL_PRODUCTO_PLAZOS` solo en sandbox; en la BD real ya existen) y probar `ADMMPP_PR.SP_MERGE_VIV_TASAS_OPEX` (ver `CAMBIOS_POR_CAPA.md`); correr
`function_app.py` con Azure Functions Core Tools (`SANDBOX_REPOSITORY=sql`); compilar la entrada Angular en el módulo real;
autenticación/roles reales; archivos de más de 20.000 filas (Blob); volúmenes.

Pruebas automáticas: `PYTHONPATH=backend python3 -m unittest discover -s tests -v` (70 pruebas).
