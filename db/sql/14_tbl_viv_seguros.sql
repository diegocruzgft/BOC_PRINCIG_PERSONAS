-- HU VIV_023. TBL_VIV_SEGUROS (tabla de Vivienda: modulo VIV): CRUD sin borrado fisico (S023-2). Es la tabla PADRE de VIV_024
-- (Tipo Seguros), que no se construye en esta entrega: no se crea aqui ninguna tabla hija ni FK. Sin ejecutar.
IF OBJECT_ID('ADMMPP.TBL_VIV_SEGUROS', 'U') IS NULL
    CREATE TABLE ADMMPP.TBL_VIV_SEGUROS (
        NUM_ID_SEGURO             INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_VIV_SEGUROS PRIMARY KEY,   -- consecutivo automatico
        STR_DESCRIPCION           VARCHAR(60) NOT NULL CONSTRAINT CK_VIV_SEGUROS_DESC CHECK (LEN(LTRIM(RTRIM(STR_DESCRIPCION))) > 0),
        BLN_ESTADO                BIT NOT NULL,            -- 1 = Activo, 0 = Inactivo (la API publica 'Activo'/'Inactivo')
        -- llave de unicidad (sin mayusculas ni espacios, S023-4): la calcula el caso de uso (config.FLAGS) y el SP la guarda
        STR_DESCRIPCION_LLAVE     VARCHAR(60) NOT NULL,
        STR_USUARIO_ACTUALIZACION VARCHAR(100) NOT NULL,
        DTM_FECHA_ACTUALIZACION   DATETIME2(0) NOT NULL
    );
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = 'UQ_VIV_SEGUROS_LLAVE')
    CREATE UNIQUE INDEX UQ_VIV_SEGUROS_LLAVE ON ADMMPP.TBL_VIV_SEGUROS (STR_DESCRIPCION_LLAVE);
GO
-- Datos FICTICIOS de arranque (11, el ultimo Inactivo). Solo si la tabla esta vacia.
IF NOT EXISTS (SELECT 1 FROM ADMMPP.TBL_VIV_SEGUROS)
    INSERT INTO ADMMPP.TBL_VIV_SEGUROS (STR_DESCRIPCION, BLN_ESTADO, STR_DESCRIPCION_LLAVE, STR_USUARIO_ACTUALIZACION, DTM_FECHA_ACTUALIZACION)
    SELECT 'SEGURO FICTICIO ' + CHAR(64 + n), CASE WHEN n = 11 THEN 0 ELSE 1 END, 'SEGUROFICTICIO' + CHAR(64 + n), 'carga.inicial', SYSUTCDATETIME()
    FROM (VALUES (1),(2),(3),(4),(5),(6),(7),(8),(9),(10),(11)) v(n);
GO
