# Punto técnico de la Ola 2: ¿tipo de parámetro nuevo o extender el de Libre Inversión? (por HU)

**Decisión aplicada (pendiente de confirmar por las personas):** igual que el piloto VIV_018 (`PUNTO_TECNICO_OPEX_VIVIENDA.md`), cada
HU se modeló como **tipo de parámetro nuevo** (`serviceType`, `CONFIG_JSON_<TIPO>`, `TBL_`, `VW_`, `SP_MERGE_` propios), sin
tocar nada de Libre Inversión.

**Lo que Kora respalda y lo que no.** El molde (`molde_parametro_pricing`) dice «Extender a VIVIENDA» para estas HU y mapea cada una a un
tipo de LI (`actp`, `corpi`, `cor`, `oie`, `tp`/`ctp`, `ftp`). Pero **Kora solo trae las columnas exactas de un tipo de LI**:
`CONFIG_JSON_OPEX = {VALID_COLUMNS: [SEGMENTO OPEX, MONTO RANGO INFERIOR, OPEX NUEVA OPERACIÓN]}`. De los demás `CONFIG_JSON_*` solo hay el nombre
(y, en S021-1, que `CONFIG_JSON_CTP` trae «RENTABILIDAD OBJETIVO NAMV» y «PARÁMETRO CUMPLIMIENTO R.O.»). Por eso **no se puede comprobar,
columna por columna, si las columnas de Vivienda coinciden con las de LI**. Lo que sí se sabe se resume por HU:

| HU | Parámetro LI de referencia | ¿Coinciden las columnas con LI? | Evidencia |
| --- | --- | --- | --- |
| VIV_022 | `actp` (Ajuste cumplimiento RO), `SP_MERGE_TASAS_AJU_CUMPLMNT_RO`, `VW_TASAS_AJUSTE_CUMPLIMIENTO_RO` | **No se puede confirmar; probablemente NO.** Vivienda: Segmento, Línea, Destino, Tipo tasa, Cluster, Rango_cluster, Ajuste_Cumplimiento_RO (7) | Kora no trae `CONFIG_JSON_ACTP`. El estilo de nombres de Vivienda (guion bajo) no es el de LI (`SEGMENTO OPEX`, `MONTO RANGO INFERIOR`, `OPEX NUEVA OPERACIÓN`, con espacios). Que existan `SP_MERGE_TASAS_AJU_CUMPLMNT_RO` y `VW_TASAS_AJUSTE_CUMPLIMIENTO_RO` sugiere tabla propia de LI, sin dato de si distingue producto o tiene Línea/Destino |
| VIV_016 | `corpi` (Costo de Riesgo PI), `SP_MERGE_COSTOS_RIESGO_PI`, `VW_COSTOS_RIESGO_PI` | **No se puede confirmar; probablemente NO.** Vivienda: Segmento, Línea, Rango_monto_inferior, Rango_PI_inferior, Subrogación, Estado_garantía, COR_PI_EA (7) | Kora no trae `CONFIG_JSON_CORPI`. La HU dice «extender `corpi` de LI a VIVIENDA»; los nombres de objeto reales (`SP_MERGE_COSTOS_RIESGO_PI`, `VW_COSTOS_RIESGO_PI`) no llevan sufijo de producto, lo que sugiere una tabla de LI. No se sabe si esa tabla ya tiene Línea, Subrogación y Estado_garantía |
| VIV_015 | `cor` (Costo de Riesgo), `SP_MERGE_COSTOS_RIESGO`, `VW_COSTOS_RIESGO` | **No se puede confirmar; probablemente NO.** Vivienda: Segmento, Línea, Rango_plazo_inferior, Rango_monto_inferior, Rango_score_inferior, Subrogación, Estado_garantía, COR_Score_EA (8) | Kora no trae `CONFIG_JSON_COR`. La HU pide «extender `cor` a VIVIENDA con columnas nuevas» (molde): reconoce que hay columnas nuevas respecto de LI, pero no dice cuáles existen ya. Ver S015-3 (la unicidad de `cor` de LI es solo la llave) |
| VIV_019 | `oie` (Otros ingresos y egresos), `SP_MERGE_TASAS_OTROS_ING_EGR_NAMV`, `TBL_TASAS_OTROS_ING_EGR_NAMV` | **No se puede confirmar; probablemente NO.** Vivienda: Segmento, Línea, Rango_plazo_inferior, Rango_monto_inferior, Otros_ingresos_y_egresos_EA (5) | Kora no trae `CONFIG_JSON_INCOME_EXPENSES`. El sufijo `NAMV` de la tabla y del SP (aparente «nueva operación» de LI, como `OPEX NUEVA OPERACIÓN` en `opex`) sugiere una estructura propia de LI; el piloto VIV_018 (misma forma de 5 columnas) siguió el mismo camino |
