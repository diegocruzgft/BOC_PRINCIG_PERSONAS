-- Tipo de parametro NUEVO (Juicio de la fabrica, confianza media; ver docs/PUNTO_TECNICO_OPEX_VIVIENDA.md).
-- 5 columnas de la HU + fecha y usuario del ultimo cargue. Llave: Segmento + Linea + Plazo inferior + Monto inferior.
-- Estructura PROPUESTA: el DDL real de TBL_TASAS_OPEX no esta en Kora.
IF OBJECT_ID('ADMMPP.TBL_OPEX_VIVIENDA', 'U') IS NULL
    CREATE TABLE ADMMPP.TBL_OPEX_VIVIENDA (
        SEGMENTO             VARCHAR(100)  NOT NULL,
        LINEA                VARCHAR(100)  NOT NULL,
        RANGO_PLAZO_INFERIOR INT           NOT NULL,
        RANGO_MONTO_INFERIOR BIGINT        NOT NULL,
        OPEX_EA              DECIMAL(9,4)  NOT NULL,   -- porcentaje 0..100 (12.5 = 12,5 %)
        FECHA_CARGUE         DATETIME2(0)  NOT NULL,   -- UTC
        USUARIO_CARGUE       VARCHAR(100)  NOT NULL,
        CONSTRAINT PK_TBL_OPEX_VIVIENDA PRIMARY KEY (SEGMENTO, LINEA, RANGO_PLAZO_INFERIOR, RANGO_MONTO_INFERIOR),
        CONSTRAINT CK_OPEX_VIV_PLAZO CHECK (RANGO_PLAZO_INFERIOR >= 0),
        CONSTRAINT CK_OPEX_VIV_MONTO CHECK (RANGO_MONTO_INFERIOR >= 0),
        CONSTRAINT CK_OPEX_VIV_EA    CHECK (OPEX_EA BETWEEN 0 AND 100),
        CONSTRAINT FK_OPEX_VIV_SEGMENTO FOREIGN KEY (SEGMENTO) REFERENCES ADMMPP.SEGMENTOS (NOMBRE),
        CONSTRAINT FK_OPEX_VIV_LINEA    FOREIGN KEY (LINEA)    REFERENCES ADMMPP.LINEAS_CREDITO (NOMBRE)
    );
-- El plazo no lleva FK porque PRODUCTO_PLAZOS no tiene el plazo como llave unica (es PRODUCTO + PLAZO):
-- se valida contra esa tabla dentro del procedimiento (producto VIVIENDA).
GO
