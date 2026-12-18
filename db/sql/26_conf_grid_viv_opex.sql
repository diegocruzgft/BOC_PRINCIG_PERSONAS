-- Configuracion de columnas Excel de HU-VIV_018 (Opex Vivienda) en ADMMPP.TBL_CONF_GRID (STR_ID = 'viv_opex', el GRID_ID del caso de uso LoadVivOpexUseCase).
-- ADMMPP.TBL_CONF_GRID es una tabla REAL del banco; sus filas reales no estan disponibles. El CREATE TABLE de abajo es un
-- SUSTITUTO DE SANDBOX (solo si la tabla no existe; STR_ID, COLUMNS_EXCEL con CHECK ISJSON). SQL escrito y NO ejecutado.
-- COLUMNS_EXCEL = arreglo JSON con los encabezados del Excel de la HU, en el orden de la HU. Script repetible (MERGE).
IF OBJECT_ID('ADMMPP.TBL_CONF_GRID') IS NULL
    CREATE TABLE ADMMPP.TBL_CONF_GRID (
        STR_ID        VARCHAR(100)  NOT NULL CONSTRAINT PK_CONF_GRID PRIMARY KEY,
        COLUMNS_EXCEL NVARCHAR(MAX) NULL CONSTRAINT CK_CONF_GRID_COLUMNS_EXCEL CHECK (COLUMNS_EXCEL IS NULL OR ISJSON(COLUMNS_EXCEL) = 1)
    );
GO
MERGE ADMMPP.TBL_CONF_GRID AS t
USING (SELECT 'viv_opex' AS STR_ID,
              N'["Segmento", "Línea", "Rango_plazo_inferior", "Rango_monto_inferior", "OPEX_EA"]' AS COLUMNS_EXCEL) AS s
ON UPPER(LTRIM(RTRIM(t.STR_ID))) = UPPER(s.STR_ID)
WHEN MATCHED THEN UPDATE SET COLUMNS_EXCEL = s.COLUMNS_EXCEL
WHEN NOT MATCHED THEN INSERT (STR_ID, COLUMNS_EXCEL) VALUES (s.STR_ID, s.COLUMNS_EXCEL);
GO
