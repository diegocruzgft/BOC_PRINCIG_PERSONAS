-- HU-VIV_020. Auditoria de cargues. ESTRUCTURA PROPUESTA (igual a la del piloto); reemplazar por TBL_CONFIG_AUDITORIA_PARAMETROS real.
-- La fila la escribe el repositorio (app-side) con el ok/message del SP: el SP real de cargue no audita (no hay SP de rechazo).
-- Nombre: TBL_VIV_AUDITORIA_<PARAM> da 39 caracteres; se usa AUD y se quitan las vocales del plural de derecha a izquierda
-- (TASAS_RENTAB_POND_ACT -> TASAS_RNTB_PND_CT) para caber en 30 (estandar MPP).
IF OBJECT_ID('ADMMPP.TBL_VIV_AUD_TASAS_RNTB_PND_CT', 'U') IS NULL
    CREATE TABLE ADMMPP.TBL_VIV_AUD_TASAS_RNTB_PND_CT (
        NUM_ID_AUDITORIA         BIGINT IDENTITY(1,1) NOT NULL CONSTRAINT PK_VIV_AUD_TRPA PRIMARY KEY,
        DTM_FECHA_HORA           DATETIME2(0)  NOT NULL,            -- UTC
        STR_USUARIO              VARCHAR(100)  NOT NULL,
        STR_RESULTADO            VARCHAR(10)   NOT NULL CONSTRAINT CK_VIV_AUD_TRPA_RES CHECK (STR_RESULTADO IN ('EXITOSO', 'RECHAZADO')),
        STR_NOMBRE_ARCHIVO       VARCHAR(260)  NULL,
        NUM_REGISTROS_NUEVOS     INT           NULL,
        NUM_REGISTROS_ANTERIORES INT           NULL,
        STR_DETALLE              NVARCHAR(2000) NULL
    );
GO
