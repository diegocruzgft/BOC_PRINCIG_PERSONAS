# Ola 4 - guía de pruebas manuales (sandbox)

Prerrequisito: `python3 backend/local_runner_ola4.py` y abrir `http://127.0.0.1:8078` (una sección por HU; «Reiniciar sandbox» borra todo).
Excel ficticios en `tests/fixtures/` (regenerar: `python3 tests/fixtures/generate_fixtures_ola4.py`).
Catálogos ficticios: segmentos especiales `SEG_ESPECIAL_FICTICIO_1/2`, segmentos `SEG_FICTICIO_A/B/C`, destinos `DESTINO_FICTICIO_1/2/3`.
Pruebas automáticas: `python3 -m unittest discover -s tests -v`.

## TO_114 Tasas segmentos especiales
| # | Caso | Pasos | Resultado esperado |
| --- | --- | --- | --- |
| 114-1 | Cargue válido | Cargar `tasas_segmentos_especiales_valido.xlsx` | «Cargue exitoso: 24 registros»; grilla de 3 páginas (10, 10, 4); usuario y fecha UTC del último cargue; título "Tasas segmentos especiales" |
| 114-2 | Orden | Recorrer la grilla | Ascendente por Segmento especial, Segmento, Destino, Seguro cuota protegida, Seguro vive la vida |
| 114-3 | Filtro mientras se escribe | Escribir `ficticio_2` en Segmento especial; `seg_ficticio_b` en Segmento; combinar | La grilla se filtra con cada tecla (12; 8; combinados). «contiene», sin distinguir mayúsculas |
| 114-4 | Borrado en cada cargue | Tras 114-1 cargar `tasas_segmentos_especiales_segundo_cargue.xlsx` | Pasa de 24 a 3 registros («se eliminaron 24 anteriores») |
| 114-5 | Fuera de catálogo | Cargar `..._fuera_de_catalogo.xlsx` | Rechazado, errores en filas 3 (Segmento especial), 4 (Segmento), 5 (Destino); la grilla anterior no cambia |
| 114-6 | Columna faltante | Cargar `..._columna_faltante.xlsx` | Rechazado: falta `ESTADO`; nada cambia |
| 114-7 | Solo consulta | Revisar pantalla; `curl -X DELETE http://127.0.0.1:8078/api/get-params` | Sin botones de editar/borrar; el servidor responde 501 |
| 114-8 | Bandera de catálogos | `OLA4_S114_VALIDATE_CATALOGS=0 python3 backend/local_runner_ola4.py` y repetir 114-5 | Se acepta (S114-3 apagado) |

## TO_116 Planta comercial
| # | Caso | Pasos | Resultado esperado |
| --- | --- | --- | --- |
| 116-1 | Cargue válido | Cargar `planta_comercial_valida.xlsx` | 12 registros; grilla de 2 páginas (10 y 2); columnas en el orden Código, Usuario, Zona |
| 116-2 | Orden por zona | Revisar la grilla | Ascendente por Zona comercial (ZONA_CENTRO, ZONA_NORTE, ZONA_ORIENTE, ZONA_SUR) |
| 116-3 | Duplicados | Con 116-1 cargado, cargar `planta_comercial_duplicados.xlsx` | Rechazado completo; errores en filas 4 y 7 con `El registro que intenta cargar ya existe para la llave <Código>` y "(filas ...)"; la grilla del caso 116-1 no cambia |
| 116-4 | Sin distinguir mayúsculas ni espacios | Excel con `COM001` y `com 001` | Rechazado como duplicado (fila 3) |
| 116-5 | Columna faltante | Cargar `planta_comercial_columna_faltante.xlsx` | Rechazado: falta `ZONA COMERCIAL` |
| 116-6 | Bandera | `OLA4_S116_DUP_IGNORE_CASE_AND_SPACES=0` al arrancar el runner y repetir 116-4 | Se acepta (solo se compara el texto exacto) |

## Pruebas que requieren al banco (no se pueden hacer aquí)
Ejecutar `db/sql_ola4/*.sql` y `SP_MERGE_SEGMENTOS_ESPECIALES` real en SQL Server; compilar el cambio Angular en el módulo real; catálogos
reales; autenticación/roles reales (Azure AD/APIM); volúmenes.
