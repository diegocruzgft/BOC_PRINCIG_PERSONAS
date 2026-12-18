-- VIV_021 RO Vivienda: columnas del Excel de cargue en ADMMPP.TBL_CONF_GRID (plantilla_backend_cargue v1). Idempotente. Sin ejecutar.
-- STR_ID = 'viv_rentab_obj' (GRID_ID del caso de uso LoadVivRentabObjUseCase); COLUMNS_EXCEL = arreglo JSON de los encabezados del Excel de la HU, en el orden de la HU.
-- ADMMPP.TBL_CONF_GRID YA EXISTE en la BD real (CHECK ISJSON sobre COLUMNS_EXCEL; no se conoce su DDL completo): el bloque IF OBJECT_ID solo crea una
-- version minima en el SANDBOX. Si la tabla real tiene otras columnas obligatorias, ajustar el INSERT.
IF OBJECT_ID('ADMMPP.TBL_CONF_GRID', 'U') IS NULL
    CREATE TABLE ADMMPP.TBL_CONF_GRID (
        STR_ID        VARCHAR(100)  NOT NULL CONSTRAINT PK_CONF_GRID PRIMARY KEY,
        COLUMNS_EXCEL NVARCHAR(MAX) NULL CONSTRAINT CK_CONF_GRID_COLUMNS_EXCEL CHECK (ISJSON(COLUMNS_EXCEL) = 1)
    );
GO

MERGE ADMMPP.TBL_CONF_GRID AS t
USING (SELECT N'viv_rentab_obj' AS STR_ID, N'["Segmento","Línea","Destino","Tipo tasa","Rango_score_inferior","Rango_monto_inferior","Rango_plazo_inferior","Clúster","Rango_cluster","Rentabilidad_objetivo","Cumplimiento_RO"]' AS COLUMNS_EXCEL) AS s
   ON UPPER(LTRIM(RTRIM(t.STR_ID))) = UPPER(s.STR_ID)
WHEN MATCHED THEN UPDATE SET COLUMNS_EXCEL = s.COLUMNS_EXCEL
WHEN NOT MATCHED THEN INSERT (STR_ID, COLUMNS_EXCEL) VALUES (s.STR_ID, s.COLUMNS_EXCEL);
GO
