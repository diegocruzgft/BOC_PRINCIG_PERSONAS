-- HU TO_114 y TO_116. SANDBOX, SIN EJECUTAR. Filas de ADMMPP.TBL_CONF_GRID con los encabezados del Excel de cada cargue
-- (STR_ID = GRID_ID del caso de uso; COLUMNS_EXCEL = arreglo JSON, en el orden de la HU; la tabla real tiene CHECK ISJSON).
-- Idempotente: si el STR_ID ya existe, solo se actualiza COLUMNS_EXCEL. ADMMPP.TBL_CONF_GRID es de la BD real (su DDL completo no esta
-- disponible: este script solo usa STR_ID y COLUMNS_EXCEL). Los STR_ID y los encabezados son SUPUESTOS a confirmar con la fila real.
-- Solo SANDBOX: si la tabla no existe (en la BD real ya existe), se crea con las dos columnas que usa el backend.
IF OBJECT_ID('ADMMPP.TBL_CONF_GRID', 'U') IS NULL
    CREATE TABLE ADMMPP.TBL_CONF_GRID (
        STR_ID VARCHAR(100) NOT NULL CONSTRAINT PK_CONF_GRID PRIMARY KEY,
        COLUMNS_EXCEL NVARCHAR(MAX) NULL CONSTRAINT CK_CONF_GRID_COLUMNS_EXCEL CHECK (COLUMNS_EXCEL IS NULL OR ISJSON(COLUMNS_EXCEL) = 1));
GO
MERGE ADMMPP.TBL_CONF_GRID AS t
USING (VALUES
    (N'tasas_seg_especiales',
     N'["SEGMENTO ESPECIAL","SEGMENTO","DESTINO","SEGURO CUOTA PROTEGIDA","SEGURO VIVE LA VIDA","TASA ESPECIAL MV","FECHA VIGENCIA","ESTADO"]'),
    (N'planta_comercial',
     N'["CÓDIGO DEL COMERCIAL","USUARIO COMERCIAL ORIGINADOR","ZONA COMERCIAL"]')
) AS s (STR_ID, COLUMNS_EXCEL)
    ON UPPER(LTRIM(RTRIM(t.STR_ID))) = UPPER(s.STR_ID)
WHEN MATCHED THEN UPDATE SET COLUMNS_EXCEL = s.COLUMNS_EXCEL
WHEN NOT MATCHED THEN INSERT (STR_ID, COLUMNS_EXCEL) VALUES (s.STR_ID, s.COLUMNS_EXCEL);
GO
