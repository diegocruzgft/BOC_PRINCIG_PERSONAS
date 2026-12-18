# Guía de pruebas manuales - HU VIV_018 OPEX Vivienda (sandbox)

Prerrequisito: `python3 backend/local_runner.py` y abrir `http://127.0.0.1:8077`. Los Excel están en `tests/fixtures/`
(datos ficticios). Catálogos ficticios: segmentos `SEG_FICTICIO_A/B/C`, líneas `LINEA_FICTICIA_1/2`, plazos 60/120/180/240.
Entre casos, use «Reiniciar sandbox» si necesita partir de vacío. Formato de la tabla: paso → resultado esperado.

| # | Caso | Pasos | Resultado esperado |
| --- | --- | --- | --- |
| 1 | Cargue válido (CA1, CA5) | Cargar `opex_vivienda_valido.xlsx` | «Cargue exitoso: 36 registros»; la grilla muestra 36 registros en 4 páginas; arriba aparecen usuario y fecha/hora UTC del cargue |
| 2 | Paginación y orden (CA3, CA4) | Recorrer las 4 páginas | 10, 10, 10 y 6 filas; orden Segmento, Línea (alfabético), plazo y monto (numérico) ascendente; primera fila `SEG_FICTICIO_A / LINEA_FICTICIA_1 / 60 / 0` |
| 3 | Filtros (CA3) | Filtrar por segmento `seg_ficticio_b` (12), línea `fict` (36), plazo `120` (12), monto `50000000` (18), y combinados | Totales entre paréntesis; texto = «contiene» sin distinguir mayúsculas; numéricos = igualdad exacta |
| 4 | Duplicado (CA2) | Cargar `opex_vivienda_duplicados.xlsx` | Rechazado; mensaje `El registro que intenta cargar ya existe para la llave <seg> - <línea> - <plazo> - <monto>` (S0, **pendiente de validación del negocio**); la grilla del caso 1 no cambia |
| 5 | Columna faltante | Cargar `opex_vivienda_columna_faltante.xlsx` | Rechazado: «Falta la columna obligatoria 'OPEX_EA'»; nada cambia |
| 6 | Columna adicional | Cargar `opex_vivienda_columna_adicional.xlsx` | Exitoso (5 registros); la columna `Comentario` se ignora; reemplaza los 36 anteriores |
| 7 | Fuera de rango | Cargar `opex_vivienda_fuera_de_rango.xlsx` | Rechazado con 3 errores (filas 2, 3 y 4: OPEX 101, monto -5, OPEX 'abc'); la fila 5 (`12.5%`) es válida; nada cambia |
| 8 | Columna duplicada | Cargar `opex_vivienda_columna_duplicada.xlsx` | Rechazado: «La columna 'OPEX_EA' está duplicada» |
| 9 | Reemplazo total (CA5) | Tras el caso 1, cargar el del caso 6 | La grilla pasa de 36 a 5 registros; usuario/fecha cambian |
| 10 | Solo consulta (CA6) | Revisar la pantalla; `curl -X DELETE http://127.0.0.1:8077/api/get-params` | No hay botones de editar/borrar; el servidor responde 501 |
| 11 | Sin auditoría | `curl -i "http://127.0.0.1:8077/api/get-audit?paramType=opex_vivienda"` | 404: la HU no exige auditar el cargue (el último cargue de la grilla sale de la tabla) |
| 12 | Catálogo contra repositorio | Excel con segmento `NO_EXISTE` | Rechazado «no existe en SEGMENTOS» (mensaje sin cambio; tabla física `TBL_SEGMENTOS`; catálogo leído del repositorio, no de lista fija) |

## Pruebas que requieren al banco (no se pueden hacer aquí)
Ejecutar `db/sql/*.sql` en SQL Server y probar `ADMMPP_PR.SP_MERGE_VIV_TASAS_OPEX` (ver `CAMBIOS_POR_CAPA.md`); correr
`function_app.py` con Azure Functions Core Tools (`SANDBOX_REPOSITORY=sql`); compilar la entrada Angular en el módulo real;
autenticación/roles reales; archivos de más de 20.000 filas (Blob); volúmenes.

Pruebas automáticas: `PYTHONPATH=backend python3 -m unittest discover -s tests -v` (99 pruebas).

---

# Guía de pruebas manuales - HU MPP_002 Evolución Grid (sandbox)

Con el sandbox arrancado y `opex_vivienda_valido.xlsx` cargado (36 registros).

| # | Caso | Pasos | Resultado esperado |
| --- | --- | --- | --- |
| M1 | Tamaño por defecto (S002-1) | Abrir la pantalla | «Registros por página» = 10; 10 filas; pie «Página 1 de 4 (36 registros)» con los botones 1 a 4 |
| M2 | 30 y 50 | Cambiar el selector a 30 y luego a 50 | 30: 2 páginas (30 y 6 filas); 50: 1 página con 36 filas; al cambiar de tamaño se vuelve a la página 1 |
| M3 | Páginas al pie | Pulsar el botón 3 y «Siguiente» | Se muestra la página pedida; la actual aparece resaltada; el total no cambia |
| M4 | Orden | Pulsar el encabezado «OPEX EA (%)» y de nuevo | ▲ ascendente y ▼ descendente en TODO el conjunto (no solo la página visible); se vuelve a la página 1 |
| M5 | Filtro con espera (S002-2) | Escribir `s` en Segmento | No se consulta (queda lo anterior) |
| M6 | Filtro desde 2 caracteres | Escribir `se` y esperar | Tras ~0,3 s se consulta: 36 registros; con `seg_ficticio_b` quedan 12 en 2 páginas; la grilla vuelve a la página 1 |
| M7 | Filtro + orden + tamaño | Filtrar `seg_ficticio_a`, ordenar por monto descendente, tamaño 10 | 12 registros, 2 páginas, el orden se respeta entre páginas |
| M8 | Parámetros inválidos | `curl "http://127.0.0.1:8077/api/get-params?paramType=opex_vivienda&size=25"` y `...&sort=x` | 400 con el motivo |
| M9 | Respuesta | `curl "http://127.0.0.1:8077/api/get-params?paramType=opex_vivienda&size=30&page=2"` | JSON con `items`(6), `total`(36), `total_pages`(2), `page_sizes`([10,30,50]) |

No se pueden probar aquí: rendimiento < 3 s con volumen real, SQL Server, grilla anidada real, componente Angular.

---

# Guía de pruebas manuales - HU TO_113 % disponibilidad de depósitos actuales (sandbox)

Pestaña «% disponibilidad depósitos actuales (TO_113)». Use «Reiniciar sandbox» para partir de cero.

| # | Caso | Pasos | Resultado esperado |
| --- | --- | --- | --- |
| D1 | Sin cargues | Reiniciar el sandbox y abrir la pestaña | La tabla queda vacía y aparece «Aun no hay cargues registrados para este parametro»; no se muestra ningún valor |
| D2 | Primer cargue | Valor `35.5`, usuario `ana.ficticia`, Guardar | «Valor guardado»; la tabla muestra fecha y hora UTC, `ana.ficticia` y `35.5`; desaparece el mensaje |
| D3 | Último valor | Guardar `40.25` con otro usuario | La vista muestra solo el último: nuevo usuario, nueva fecha, `40.25` (una sola fila, sin controles de orden) |
| D4 | Valor inválido | Guardar `abc`, `101`, `-1` y `10.12345` | Mensaje de error; la vista conserva el último valor válido |
| D5 | API | `curl "http://127.0.0.1:8077/api/get-params?paramType=currentDeposists_percentageAv"` | `{"ultimo_cargue": {"usuario","fecha_hora","valor"}}` (o `null` + `mensaje` sin cargues) |

No se pueden probar aquí: la tabla y el SP reales (`TBL_PORCENTAJE_DEPOSITOS_ACT`, `SP_GET_PORC_DEPOSITOS_ACT`), el formulario Angular real y sus validaciones reales.

---

# Guía de pruebas manuales - HU TO_115 Segmento especial (sandbox)

Pestaña «Segmento especial (TO_115)». Datos ficticios sembrados sin orden: Segmento Zeta, alfa, Álamo, Beta, segmento beta 2, Gamma, Épsilon, delta (8).

| # | Caso | Pasos | Resultado esperado |
| --- | --- | --- | --- |
| S1 | Sin Id (criterio 1) | Abrir la pestaña | La grilla tiene una sola columna: Descripción; no aparece «Id Segmento Especial» |
| S2 | Orden (criterio 2) | Mirar el orden inicial | Álamo, alfa, Beta, delta, Épsilon, Gamma, segmento beta 2, Segmento Zeta (alfabético ascendente, sin distinguir mayúsculas ni tildes); el encabezado muestra ▲ |
| S3 | Filtro al escribir (criterio 3) | Escribir `b`, luego `be` y esperar | Con `b` no consulta; con `be` consulta tras ~0,3 s y quedan Beta y segmento beta 2 (2 registros); mayúsculas no importan (`BETA` igual) |
| S4 | Sin resultados | Escribir `zzz` | Grilla vacía, «0 registros»; al borrar el texto vuelven los 8 |
| S5 | Paginación común | Cambiar el tamaño a 30 y 50 | Siempre una página (8 registros); el orden se mantiene |
| S6 | Descendente | Pulsar el encabezado Descripción | ▼ y orden inverso (Segmento Zeta primero) |
| S7 | Lista (selects) | `curl "http://127.0.0.1:8077/api/get-params?paramType=special_segments_catalog"` | 8 elementos con `id` y `descripcion` en el mismo orden alfabético |
| S8 | API de la grilla | `curl "http://127.0.0.1:8077/api/get-params?paramType=special_segments_admin&descripcion=beta"` | `total` 2 y `hidden_fields: ["id"]` (el Id viaja pero la pantalla no lo muestra) |

No se pueden probar aquí: la vista y el SP reales, la colación de SQL Server, todas las pantallas que consumen la tabla, el Angular real.
