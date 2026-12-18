-- Configuracion de columnas Excel de HU-VIV_020 (RP Actual Vivienda) en ADMMPP.TBL_CONF_GRID (STR_ID = 'viv_rp_actual', el GRID_ID del caso de uso LoadVivRpActualUseCase).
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
USING (SELECT 'viv_rp_actual' AS STR_ID,
              N'["Segmento", "Línea", "Rango_inferior_RP_actual", "Clúster", "Rango_cluster", "Piso_RP_actual", "Techo_RP_actual", "Parametro_ponderacion_portafolio_actual", "Parametro_ponderacion_portafolio_nuevo"]' AS COLUMNS_EXCEL) AS s
ON UPPER(LTRIM(RTRIM(t.STR_ID))) = UPPER(s.STR_ID)
WHEN MATCHED THEN UPDATE SET COLUMNS_EXCEL = s.COLUMNS_EXCEL
WHEN NOT MATCHED THEN INSERT (STR_ID, COLUMNS_EXCEL) VALUES (s.STR_ID, s.COLUMNS_EXCEL);
GO
