-- Auditoria de cargues. ESTRUCTURA PROPUESTA: el DDL real de TBL_CONFIG_AUDITORIA_PARAMETROS NO se encontro en Kora
-- (solo su nombre y que guarda usuario, fecha y hora, valor anterior y nuevo en otras HU). Reemplazar por la real.
IF OBJECT_ID('ADMMPP.TBL_AUDITORIA_OPEX_VIVIENDA', 'U') IS NULL
    CREATE TABLE ADMMPP.TBL_AUDITORIA_OPEX_VIVIENDA (
        ID_AUDITORIA         BIGINT IDENTITY(1,1) NOT NULL CONSTRAINT PK_AUD_OPEX_VIV PRIMARY KEY,
        FECHA_HORA           DATETIME2(0)  NOT NULL,            -- UTC
        USUARIO              VARCHAR(100)  NOT NULL,
        RESULTADO            VARCHAR(10)   NOT NULL CONSTRAINT CK_AUD_OPEX_VIV_RES CHECK (RESULTADO IN ('EXITOSO', 'RECHAZADO')),
        NOMBRE_ARCHIVO       VARCHAR(260)  NULL,
        REGISTROS_NUEVOS     INT           NULL,                -- filas del archivo (cargue exitoso)
        REGISTROS_ANTERIORES INT           NULL,                -- filas reemplazadas
        DETALLE              NVARCHAR(2000) NULL                -- errores (cargue rechazado)
    );
GO
