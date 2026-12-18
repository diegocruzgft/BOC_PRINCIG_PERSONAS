# Guía de pruebas manuales - Ola 2 (sandbox)

Prerrequisito: `python3 backend/local_runner.py` y abrir `http://127.0.0.1:8077`; elegir el parámetro en la lista desplegable (o abrir
`http://127.0.0.1:8077/?paramType=<tipo>`). Los Excel están en `tests/fixtures/<tipo>_*.xlsx` (datos ficticios). Catálogos ficticios:
segmentos `SEG_FICTICIO_A/B/C`, líneas `LINEA_FICTICIA_1/2`, destinos `DESTINO_FICTICIO_1/2`, tipos de tasa `TASA_FICTICIA_FIJA/VARIABLE`,
clústeres `CLUSTER_FICTICIO_A/B`, rangos `RANGO_FICTICIO_1/2`, estados de garantía `Nuevo/Usada`, productos `VIVIENDA`, `PRODUCTO_FICTICIO_A/B`
(plazos 60/120/180/240 para VIVIENDA). Entre casos use «Reiniciar sandbox». Cada parámetro tiene el mismo juego de 6 Excel:
`_valido`, `_duplicados`, `_columna_faltante`, `_columna_adicional`, `_fuera_de_rango`, `_columna_duplicada`.

**Casos comunes** (aplican a cada HU; los datos esperados por HU están en su sección): 1) cargar `_valido`: «Cargue exitoso» y grilla con
usuario y fecha/hora UTC; 2) recorrer las páginas: 10 filas por página y orden de la HU; 3) filtros; 4) `_duplicados`: rechazado con
`El registro que intenta cargar ya existe para la llave <valores separados por " - ">` y la grilla no cambia; 5) `_columna_faltante`:
rechazado «Falta la columna obligatoria»; 6) `_columna_adicional`: exitoso (5 registros), la columna `Comentario` se ignora y reemplaza
lo anterior; 7) `_fuera_de_rango`: rechazado con un solo mensaje del SP (sin fila); 8) `_columna_duplicada`: rechazado;
9) segundo cargue exitoso: la grilla se reemplaza por completo; 10) solo Excel: no hay botones de editar ni borrar y
`curl -X DELETE http://127.0.0.1:8077/api/get-params` responde 501; 11) auditoría:
`curl "http://127.0.0.1:8077/api/get-audit?paramType=<tipo>"`.

## VIV_022 Cumplimiento RO (`cumplimiento_ro_vivienda`)
| Caso | Esperado |
| --- | --- |
| `_valido` | 36 registros en 4 páginas (10, 10, 10, 6); primera fila `SEG_FICTICIO_A / LINEA_FICTICIA_1 / DESTINO_FICTICIO_1 / TASA_FICTICIA_FIJA / CLUSTER_FICTICIO_B / RANGO_FICTICIO_1`, ajuste `0.05` |
| Filtros | segmento `seg_ficticio_b` = 11; línea `LINEA_FICTICIA_2` = 15; destino `destino_ficticio_1` = 16; tipo tasa `variable` = 16; clúster `cluster_ficticio_a` = 14; rango `rango_ficticio_2` = 21; segmento A + tipo tasa `FIJA` + clúster B = 4 |
| `_duplicados` | `El registro que intenta cargar ya existe para la llave Segmento=SEG_FICTICIO_B, Línea=LINEA_FICTICIA_1, Destino=DESTINO_FICTICIO_1, Tipo tasa=TASA_FICTICIA_VARIABLE, Clúster=CLUSTER_FICTICIO_B, Rango clúster=RANGO_FICTICIO_2` (S0 v2, sin número de fila) |
| `_fuera_de_rango` | rechazado con UN mensaje del SP (el del primer paso que falla: `Verifique los campos obligatorios y sus tipos: ...`, por el `abc`); sin número de fila; no se carga nada |
| Valores | `-1`, `1`, `0`, `-0.0001`, `"-100%"`, `"12.5%"` válidos; `1.0001`, `"101%"`, `0.12345` (5 decimales) rechazados |

## Pruebas que requieren al banco (no se pueden hacer aquí)
Ejecutar `db/sql/*.sql` en SQL Server y probar los `SP_MERGE_*`; correr `function_app.py` con Azure Functions Core Tools
(`SANDBOX_REPOSITORY=sql`); compilar los snippets Angular en el módulo real; autenticación/roles reales; catálogos reales (TO_094, VIV_002/003/005/006/012,
TO_096/098/099); archivos de más de 20.000 filas (Blob); volúmenes; validación del negocio de los supuestos (ver `SUPUESTOS_OLA2.md`).

## VIV_016 CoR por PI (`cor_pi_vivienda`)
| Caso | Esperado |
| --- | --- |
| `_valido` | 36 registros (10, 10, 10, 6); primera fila `SEG_FICTICIO_A / LINEA_FICTICIA_1 / 0 / 0 / Sí / Usada`, CoR `0.0375`; el Excel mezcla Subrogación `TRUE` de Excel y texto `No` |
| Filtros | segmento `seg_ficticio_b` = 12; línea 2 = 21; monto `50000000` = 12; PI `0.05` o `5%` = 10; PI `0` = 13; subrogación `No` = 17, `Sí`/`si` = 19; estado `nuevo` = 19; segmento A + monto 0 + `No` = 2 |
| `_duplicados` | mensaje fijo del SP real de VIV_016: `El archivo contiene registros duplicados por Segmento, Línea, Rango monto, Rango PI, Subrogación y Estado garantía.` (sin fila) |
| `_fuera_de_rango` | rechazado con UN mensaje del SP (el del primer paso que falla: `Verifique los campos obligatorios y sus tipos: ...`, por el `abc`); sin número de fila; no se carga nada |
| Orden | monto 9 antes que 100 (numérico); PI 0.05 antes que 0.5; Sí antes que No; Nuevo antes que Usada |

## VIV_015 CoR por Score (`cor_score_vivienda`)
| Caso | Esperado |
| --- | --- |
| `_valido` | 36 registros (10, 10, 10, 6); primera fila `SEG_FICTICIO_A / LINEA_FICTICIA_1 / plazo 12 / monto 0 / score 0 / No / Nuevo`, CoR `0.05` (el orden pone monto y score antes que plazo, S015-1) |
| Filtros | segmento `seg_ficticio_c` = 8; línea 2 = 18; plazo `60` = 21; monto `0` = 18; score `500` = 19; subrogación `No` = 17, `Sí` = 19; estado `usada` = 17; segmento A + plazo 12 + `No` = 2 |
| `_duplicados` | `El registro que intenta cargar ya existe para la llave Segmento=SEG_FICTICIO_A, Línea=LINEA_FICTICIA_1, Plazo=12, Monto=50000000, Score=500, Subrogación=No, Estado=Nuevo` (SP real de VIV_015, sin fila) |
| `_fuera_de_rango` | rechazado con UN mensaje del SP (el del primer paso que falla: `Verifique los campos obligatorios y sus tipos: ...`, por el `abc`); sin número de fila; no se carga nada |

## VIV_019 Otros ingresos y egresos (`otros_ing_egr_vivienda`)
| Caso | Esperado |
| --- | --- |
| `_valido` | 36 registros (10, 10, 10, 6); primera fila `SEG_FICTICIO_A / LINEA_FICTICIA_1 / 60 / 0`, valor `-0.03`; hay valores negativos, cero y positivos |
| Filtros | segmento `seg_ficticio_b` = 12; línea `fict` = 36; plazo `120` = 12; monto `50000000` = 18; A + línea 2 + 180 + 0 = 1 |
| `_duplicados` | `...llave Segmento=SEG_FICTICIO_C, Línea=LINEA_FICTICIA_2, Rango plazo inferior=180, Rango monto inferior=50000000` (S0 v2, sin fila) |
| `_fuera_de_rango` | rechazado con UN mensaje del SP (el del primer paso que falla: `Verifique los campos obligatorios y sus tipos: ...`, por el `abc`); sin número de fila; no se carga nada |
| Redondeo | un Excel con valor `0.12345` se carga y la grilla muestra `0.1235` (a diferencia de las otras HU, que lo rechazan) |
| Plazo | plazo `61` (no está en el catálogo VIVIENDA) → «no existe en PRODUCTO_PLAZOS» |

## VIV_021 RO Vivienda (`ro_vivienda`)
| Caso | Esperado |
| --- | --- |
| `_valido` | 36 registros (10, 10, 10, 6); 11 columnas en la grilla; primera fila `SEG_FICTICIO_A / LINEA_FICTICIA_1 / DESTINO_FICTICIO_1 / TASA_FICTICIA_FIJA / 0 / 0 / 60 / CLUSTER_FICTICIO_B / RANGO_FICTICIO_2` |
| Filtros (solo 6) | segmento `seg_ficticio_c` = 11; línea 2 = 20; destino `destino_ficticio_1` = 18; tipo tasa `variable` = 21; clúster `cluster_ficticio_b` = 18; rango `rango_ficticio_2` = 13; A + destino 1 + clúster B = 5 |
| `_duplicados` | `...llave Segmento=SEG_FICTICIO_C, Línea=LINEA_FICTICIA_2, Destino=DESTINO_FICTICIO_2, Tipo tasa=TASA_FICTICIA_FIJA, Rango score inferior=0, Rango monto inferior=0, Rango plazo inferior=120, Clúster=CLUSTER_FICTICIO_B, Rango clúster=RANGO_FICTICIO_1` (S0 v2, sin fila) |
| `_fuera_de_rango` | rechazado con UN mensaje del SP (el del primer paso que falla: `Verifique los campos obligatorios y sus tipos: ...`, por el `abc`); sin número de fila; no se carga nada |
| `_columna_faltante` | «Falta la columna obligatoria 'Cumplimiento_RO'» |

## VIV_014 Factor Ajuste FTP (`factor_ajuste_ftp_vivienda`): Excel y edición manual
Esta HU **sí** tiene edición: en la grilla cada fila tiene el botón «Editar factor_ajuste_ftp» (no hay botón de borrar ni de crear); el caso 10 de los casos comunes no aplica.

| Caso | Esperado |
| --- | --- |
| `_valido` | 16 registros en 2 páginas (10 y 6); primera fila `PRODUCTO_FICTICIO_A / TASA_FICTICIA_FIJA / 60`, factor `-0.05` |
| Filtros | producto `vivienda` = 8; `producto_ficticio` = 8; tipo `fija` = 8; plazo `120` = 6; VIVIENDA + FIJA + 60 = 1 |
| `_duplicados` | `El registro que intenta cargar ya existe para el producto VIVIENDA` (SP real de VIV_014, sin fila) |
| `_fuera_de_rango` | rechazado con UN mensaje del SP (el del primer paso que falla: `Verifique los campos obligatorios y sus tipos: ...`, por el `abc`); sin número de fila; no se carga nada |
| Par producto-plazo | un Excel con `PRODUCTO_FICTICIO_A` y plazo `240` se rechaza (240 solo existe para VIVIENDA y B) |
| Edición válida | cargar `_valido`; editar la fila `VIVIENDA / TASA_FICTICIA_FIJA / 60` con `5%`: la grilla muestra `0.05`, el «Último cargue» pasa al usuario que editó y `curl "http://127.0.0.1:8077/api/get-audit?paramType=factor_ajuste_ftp_vivienda"` muestra una fila `EDICION` con `factor_ajuste_ftp: -0.08 -> 0.05` |
| Edición inválida | valores `5`, `-101%`, `abc`, `0.12345` o vacío: rechazada, el registro no cambia y no se audita |
| Sin crear ni borrar | `curl -X PUT -H "Content-Type: application/json" -d '{"clave":{"producto":"VIVIENDA","tipo_tasa":"TASA_FICTICIA_FIJA","plazo":999},"cambios":{"factor_ajuste_ftp":0.1}}' "http://127.0.0.1:8077/api/update-param?paramType=factor_ajuste_ftp_vivienda"` responde 404; cambiar un campo de la llave responde 400; `DELETE` responde 501 |
| Excel después de editar | cargar de nuevo `_valido`: el valor editado se pierde (S014-3) y la auditoría conserva `EXITOSO`, `EDICION`, `EXITOSO` |
