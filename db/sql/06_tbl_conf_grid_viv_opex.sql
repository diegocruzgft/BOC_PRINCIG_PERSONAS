-- Fila de ADMMPP.TBL_CONF_GRID para el cargue de OPEX Vivienda (HU-VIV_018). Idempotente (MERGE).
-- STR_ID = 'viv_opex' (GRID_ID del caso de uso LoadVivOpexUseCase). COLUMNS_EXCEL = array JSON con los encabezados del Excel, en el orden de la HU.
-- SUPUESTO: la fila real de TBL_CONF_GRID no esta disponible; el formato (array JSON de encabezados) es el que lee VivOpexRepository.get_columns_excel.
-- SQL escrito y NO ejecutado (no hay SQL Server en el entorno de construccion).
MERGE ADMMPP.TBL_CONF_GRID AS t
USING (SELECT 'viv_opex' AS STR_ID,
              N'["Segmento","Línea","Rango_plazo_inferior","Rango_monto_inferior","OPEX_EA"]' AS COLUMNS_EXCEL) AS s
ON UPPER(LTRIM(RTRIM(t.STR_ID))) = UPPER(s.STR_ID)
WHEN MATCHED THEN UPDATE SET COLUMNS_EXCEL = s.COLUMNS_EXCEL
WHEN NOT MATCHED THEN INSERT (STR_ID, COLUMNS_EXCEL) VALUES (s.STR_ID, s.COLUMNS_EXCEL);
GO
