-- Auditoria de cargues, escrita POR EL REPOSITORIO (app-side) con el ok/message que devuelve el SP: el SP real no audita
-- (el SP_MERGE_VIV_RECHAZ_TASAS_OPEX propuesto antes se retiro). ESTRUCTURA PROPUESTA: el DDL real de TBL_CONFIG_AUDITORIA_PARAMETROS NO se encontro en Kora
-- (solo su nombre y que guarda usuario, fecha y hora, valor anterior y nuevo en otras HU). Reemplazar por la real
-- (y por FileLoadControlRepository en backend) cuando se tenga el codigo del banco.
IF OBJECT_ID('ADMMPP.TBL_VIV_AUDITORIA_TASAS_OPEX', 'U') IS NULL
    CREATE TABLE ADMMPP.TBL_VIV_AUDITORIA_TASAS_OPEX (
        NUM_ID_AUDITORIA         BIGINT IDENTITY(1,1) NOT NULL CONSTRAINT PK_VIV_AUD_TASAS_OPEX PRIMARY KEY,
        DTM_FECHA_HORA           DATETIME2(0)  NOT NULL,            -- UTC
        STR_USUARIO              VARCHAR(100)  NOT NULL,
        STR_RESULTADO            VARCHAR(10)   NOT NULL CONSTRAINT CK_VIV_AUD_TASAS_OPEX_RES CHECK (STR_RESULTADO IN ('EXITOSO', 'RECHAZADO')),
        STR_NOMBRE_ARCHIVO       VARCHAR(260)  NULL,
        NUM_REGISTROS_NUEVOS     INT           NULL,                -- filas del archivo (cargue exitoso)
        NUM_REGISTROS_ANTERIORES INT           NULL,                -- filas reemplazadas
        STR_DETALLE              NVARCHAR(2000) NULL                -- errores (cargue rechazado)
    );
GO
