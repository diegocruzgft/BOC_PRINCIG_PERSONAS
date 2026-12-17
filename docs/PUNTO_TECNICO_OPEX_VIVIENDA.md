# Punto técnico: OPEX Vivienda (5 columnas) frente a OPEX Libre Inversión (3 columnas)

**Pregunta de la petición:** ¿tipo de parámetro nuevo (recomendado) o adaptar el existente?
**Elegido en el sandbox (Juicio de la fábrica, confianza media): tipo nuevo `opex_vivienda`** con su `CONFIG_JSON_OPEX_VIVIENDA`,
`TBL_OPEX_VIVIENDA`, `VW_OPEX_VIVIENDA` y `SP_MERGE_OPEX_VIVIENDA`. No se tocó nada de Libre Inversión.

## Qué respalda Kora
- `opex` de LI: `products:[LIBRE_INVERSION]`, `CONFIG_JSON_OPEX = {VALID_COLUMNS:[SEGMENTO OPEX, MONTO RANGO INFERIOR, OPEX NUEVA OPERACIÓN]}`, caso de uso `load_*_use_case.py`, `SP_MERGE_TASAS_OPEX`, vista `VW_TASAS_OPEX` [molde_parametro_pricing; mpp_sql_dbpricing > main].
- Cada tipo tiene su entrada de front con **un solo conjunto de columnas** y su propia variable `CONFIG_JSON_<TIPO>`; la consulta se resuelve por `serviceType` en `VIEWS_BY_PARAM_TYPE`.
- Cada cargue exitoso reemplaza toda la información [hu_viv_018, CA5].
- Vivienda agrega Línea y Plazo; la llave de 4 campos difiere de la de 3 columnas de LI.

## Razones del tipo nuevo (derivadas de lo anterior)
1. 5 columnas no caben en la entrada de 3 sin modificar el parámetro en producción de LI.
2. Si compartieran tabla, el reemplazo total de un Excel de Vivienda podría borrar los datos de LI (Kora no dice si la tabla real distingue producto).
3. Aislamiento: no cambia el comportamiento de lo ya productivo.

## Lo que contradice o no se puede confirmar
- **El molde dice «Extender a VIVIENDA»** para VIV_018. Podría ser válido si la tabla real ya tiene producto y línea, o si «extender» solo significa añadir una entrada de front con `products:['VIVIENDA']`. Kora no trae el DDL real, el código de `SP_MERGE_TASAS_OPEX` ni la definición real de `CONFIG_JSON_OPEX` más allá de `VALID_COLUMNS`.
- Cambiar de decisión implicaría rehacer tabla, procedimiento y configuración (las capas están separadas), no el resto del sandbox.

## Qué falta para decidir (con el banco)
DDL de `TBL_TASAS_OPEX`/`VW_TASAS_OPEX`/`SP_MERGE_TASAS_OPEX`; si distinguen producto; nombre oficial del tipo y de los objetos (D7); aprobación de las personas (D8).
