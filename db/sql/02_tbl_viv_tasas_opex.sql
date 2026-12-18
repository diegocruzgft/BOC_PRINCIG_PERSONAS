-- Tipo de parametro NUEVO de Vivienda (ver docs/PUNTO_TECNICO_OPEX_VIVIENDA.md). Estandar MPP: ADMMPP.TBL_VIV_<PLURAL>;
-- se usa TASAS_OPEX (mismo plural que la tabla real TBL_TASAS_OPEX de Libre Inversion) con el modulo VIV.
-- Estilo de las tablas reales VIV_015/016: id identity, catalogos por ID (Segmento -> NUM_ID_SEGMENTO, Linea ->
-- NUM_ID_PRODUCTOS_TIPO_CREDITO), STR_USUARIO_CREACION / DTM_FECHA_CREACION datetime2(3), porcentaje como fraccion
-- decimal(9,6) (12,5 % = 0.125000), llave unica sobre los 4 campos de la HU. FK logicas (sin constraint), como en la referencia.
-- Estructura PROPUESTA: el DDL real de TBL_TASAS_OPEX no esta en Kora.
IF OBJECT_ID('ADMMPP.TBL_VIV_TASAS_OPEX', 'U') IS NULL
    CREATE TABLE ADMMPP.TBL_VIV_TASAS_OPEX (
        NUM_ID_TASA_OPEX              INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_VIV_TASAS_OPEX PRIMARY KEY,
        NUM_ID_SEGMENTO               INT           NOT NULL,   -- FK logica a ADMMPP.TBL_SEGMENTOS
        NUM_ID_PRODUCTOS_TIPO_CREDITO INT           NOT NULL,   -- la Linea; FK logica a TBL_VIV_LINEAS_CREDITO (sandbox)
        NUM_RANGO_PLAZO_INFERIOR      INT           NOT NULL,   -- validado contra ADMMPP.TBL_PRODUCTO_PLAZOS
        NUM_RANGO_MONTO_INFERIOR      BIGINT        NOT NULL,
        NUM_OPEX_EA                   DECIMAL(9,6)  NOT NULL,   -- fraccion 0..1 (12,5 % = 0.125000)
        STR_USUARIO_CREACION          VARCHAR(100)  NOT NULL,
        DTM_FECHA_CREACION            DATETIME2(3)  NOT NULL,   -- UTC (la envia el backend en ProcessedDate)
        CONSTRAINT UQ_VIV_TASAS_OPEX UNIQUE (NUM_ID_SEGMENTO, NUM_ID_PRODUCTOS_TIPO_CREDITO, NUM_RANGO_PLAZO_INFERIOR, NUM_RANGO_MONTO_INFERIOR),
        CONSTRAINT CK_VIV_TASAS_OPEX_PLAZO CHECK (NUM_RANGO_PLAZO_INFERIOR > 0),
        CONSTRAINT CK_VIV_TASAS_OPEX_MONTO CHECK (NUM_RANGO_MONTO_INFERIOR >= 0),
        CONSTRAINT CK_VIV_TASAS_OPEX_EA    CHECK (NUM_OPEX_EA BETWEEN 0 AND 1)
    );
GO
