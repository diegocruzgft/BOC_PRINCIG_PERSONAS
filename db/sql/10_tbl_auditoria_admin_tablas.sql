-- Auditoria de las TABLAS ADMINISTRABLES (TO_100, VIV_023). ESTRUCTURA PROPUESTA: el DDL real de
-- TBL_CONFIG_AUDITORIA_PARAMETROS (S100-3: usuario, fecha y hora, operacion, valor anterior y nuevo) NO esta disponible.
-- En el banco: en vez de esta tabla, el SP_MERGE_* inserta en la auditoria estandar con sus columnas reales. Sin ejecutar.
-- Tabla general (sin modulo): la comparten Estamentos (general/Libre Inversion) y Seguros Vivienda. Nombres <= 30 caracteres.
IF OBJECT_ID('ADMMPP.TBL_AUDITORIA_ADMIN_TABLAS', 'U') IS NULL
    CREATE TABLE ADMMPP.TBL_AUDITORIA_ADMIN_TABLAS (
        NUM_ID_AUDITORIA   BIGINT IDENTITY(1,1) NOT NULL CONSTRAINT PK_AUD_ADMIN_TABLAS PRIMARY KEY,
        STR_PARAMETRO      VARCHAR(50)   NOT NULL,         -- llave de la tabla: 'estamentos', 'seguros_vivienda'
        DTM_FECHA_HORA     DATETIME2(0)  NOT NULL,         -- UTC
        STR_USUARIO        VARCHAR(100)  NOT NULL,
        STR_OPERACION      VARCHAR(10)   NOT NULL CONSTRAINT CK_AUD_ADMIN_OP CHECK (STR_OPERACION IN ('CREAR', 'EDITAR', 'ELIMINAR')),
        NUM_ID_REGISTRO    INT           NOT NULL,
        LOB_VALOR_ANTERIOR NVARCHAR(MAX) NULL,             -- JSON del registro antes (EDITAR, ELIMINAR)
        LOB_VALOR_NUEVO    NVARCHAR(MAX) NULL              -- JSON del registro despues (CREAR, EDITAR)
    );
GO
