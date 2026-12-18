-- Tipo de parametro NUEVO de Vivienda (ver docs/PUNTO_TECNICO_OPEX_VIVIENDA.md). Estandar MPP: ADMMPP.TBL_VIV_<PLURAL>;
-- se usa TASAS_OPEX (mismo plural que la tabla real TBL_TASAS_OPEX de Libre Inversion) con el modulo VIV.
-- 5 columnas de la HU + fecha y usuario del ultimo cargue. Llave: Segmento + Linea + Plazo inferior + Monto inferior.
-- Estructura PROPUESTA: el DDL real de TBL_TASAS_OPEX no esta en Kora.
IF OBJECT_ID('ADMMPP.TBL_VIV_TASAS_OPEX', 'U') IS NULL
    CREATE TABLE ADMMPP.TBL_VIV_TASAS_OPEX (
        STR_SEGMENTO             VARCHAR(100)  NOT NULL,
        STR_LINEA                VARCHAR(100)  NOT NULL,
        NUM_RANGO_PLAZO_INFERIOR INT           NOT NULL,
        NUM_RANGO_MONTO_INFERIOR BIGINT        NOT NULL,
        NUM_OPEX_EA              DECIMAL(9,4)  NOT NULL,   -- porcentaje 0..100 (12.5 = 12,5 %)
        DTM_FECHA_CARGUE         DATETIME2(0)  NOT NULL,   -- UTC
        STR_USUARIO_CARGUE       VARCHAR(100)  NOT NULL,
        CONSTRAINT PK_VIV_TASAS_OPEX PRIMARY KEY (STR_SEGMENTO, STR_LINEA, NUM_RANGO_PLAZO_INFERIOR, NUM_RANGO_MONTO_INFERIOR),
        CONSTRAINT CK_VIV_TASAS_OPEX_PLAZO CHECK (NUM_RANGO_PLAZO_INFERIOR >= 0),
        CONSTRAINT CK_VIV_TASAS_OPEX_MONTO CHECK (NUM_RANGO_MONTO_INFERIOR >= 0),
        CONSTRAINT CK_VIV_TASAS_OPEX_EA    CHECK (NUM_OPEX_EA BETWEEN 0 AND 100),
        CONSTRAINT FK_VIV_TASAS_OPEX_SEGMENTO FOREIGN KEY (STR_SEGMENTO) REFERENCES ADMMPP.TBL_SEGMENTOS (STR_NOMBRE),
        CONSTRAINT FK_VIV_TASAS_OPEX_LINEA    FOREIGN KEY (STR_LINEA)    REFERENCES ADMMPP.TBL_VIV_LINEAS_CREDITO (STR_NOMBRE)
    );
-- El plazo no lleva FK porque TBL_VIV_PRODUCTO_PLAZOS no tiene el plazo como llave unica (es PRODUCTO + PLAZO):
-- se valida contra esa tabla dentro del procedimiento (producto VIVIENDA).
GO
