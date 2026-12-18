-- REPLICA DEL DDL REAL PARA SANDBOX de las tablas y vistas de VIV_014, VIV_015 y VIV_016. GENERADO por tools/generar_sql.py.
-- Esos objetos YA EXISTEN en la BD real (TBL_VIV_FACTOR_AJUSTE_FTP, TBL_VIV_COSTO_RIESGO, TBL_VIV_COSTO_RIESGO_PI y sus vistas VW_*):
-- aqui se crean SOLO en el sandbox, con el mismo nombre y las columnas de la referencia (sf216_sp_reference). En la BD real NO se
-- crea ni modifica nada de esto. Los tipos y nombres que la referencia no da son SUPUESTOS marcados en cada objeto.
-- Esquema: tabla en ADMMPP; vista en ADMMPP (como VW_VIV_FACTOR_AJUSTE_FTP en la referencia).

-- SOLO SANDBOX. Auditoria compartida de cargues de VIV_014, VIV_015 y VIV_016. Esos parametros YA EXISTEN en la BD real y no se crea una
-- auditoria propia por parametro; la auditoria real es TBL_CONFIG_AUDITORIA_PARAMETROS (DDL desconocido, por confirmar). Esta tabla no
-- existe en la BD real: la escribe el repositorio (y, en la edicion de VIV_014, el SP propuesto) para que el sandbox muestre
-- ultimo cargue e historial. ESTRUCTURA PROPUESTA.
IF OBJECT_ID('ADMMPP.TBL_VIV_AUDITORIA_CARGUES', 'U') IS NULL
    CREATE TABLE ADMMPP.TBL_VIV_AUDITORIA_CARGUES (
        NUM_ID_AUDITORIA         BIGINT IDENTITY(1,1) NOT NULL CONSTRAINT PK_VIV_AUDITORIA_CARGUES PRIMARY KEY,
        STR_PARAMETRO            VARCHAR(60)   NOT NULL,            -- paramType (p. ej. cor_score_vivienda)
        DTM_FECHA_HORA           DATETIME2(0)  NOT NULL,            -- UTC
        STR_USUARIO              VARCHAR(100)  NOT NULL,
        STR_RESULTADO            VARCHAR(10)   NOT NULL CONSTRAINT CK_VIV_AUD_CARGUES_RES CHECK (STR_RESULTADO IN ('EXITOSO', 'RECHAZADO', 'EDICION')),
        STR_NOMBRE_ARCHIVO       VARCHAR(260)  NULL,
        NUM_REGISTROS_NUEVOS     INT           NULL,
        NUM_REGISTROS_ANTERIORES INT           NULL,
        STR_DETALLE              NVARCHAR(2000) NULL                -- mensaje del SP (rechazo) o valor anterior y nuevo (edicion)
    );
GO

-- VIV_014 Factor Ajuste FTP Vivienda
-- Replica del DDL real para sandbox: ADMMPP.TBL_VIV_FACTOR_AJUSTE_FTP
IF OBJECT_ID('ADMMPP.TBL_VIV_FACTOR_AJUSTE_FTP', 'U') IS NULL
    CREATE TABLE ADMMPP.TBL_VIV_FACTOR_AJUSTE_FTP (
        NUM_ID_FACTOR_AJUSTE_FTP         INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_VIV_FACTOR_AJUSTE_FTP PRIMARY KEY,
        NUM_ID_PRODUCTO                  INT NOT NULL,   -- FK logica a ADMMPP.TBL_PRODUCTOS
        NUM_ID_TIPO_TASA                 INT NOT NULL,   -- FK logica a ADMMPP.TBL_TIPO_TASA_GEN
        NUM_PLAZO                        INT NOT NULL,
        NUM_FACTOR_AJUSTE_FTP            DECIMAL(9,6) NOT NULL,   -- fraccion decimal (0.125 = 12,5 %)
        STR_USUARIO_CREACION             VARCHAR(100) NOT NULL,
        DTM_FECHA_CREACION               DATETIME2(3) NOT NULL,
        CONSTRAINT UQ_VIV_FACTOR_AJUSTE_FTP UNIQUE (NUM_ID_PRODUCTO, NUM_ID_TIPO_TASA, NUM_PLAZO)
    );
-- El plazo se valida en el procedimiento contra ADMMPP.TBL_PRODUCTO_PLAZOS (no lleva FK).
GO

-- REPLICA DEL DDL REAL PARA SANDBOX de la vista ADMMPP.VW_VIV_FACTOR_AJUSTE_FTP (existe en la BD real; no se crea ni modifica alli).
-- Columnas: las que cita la referencia (VIV_014) o las que lee el backend (_COLUMNS).
-- SUPUESTO: el nombre numFactorAjusteFtp del valor en porcentaje; la referencia solo dice 'el valor en porcentaje (decimal x 100)'.
CREATE OR ALTER VIEW ADMMPP.VW_VIV_FACTOR_AJUSTE_FTP AS
SELECT c0.STR_DESCRIPCION AS strDescripcionProducto,
       c1.STR_DSCRP_TIPO AS strTipoTasa,
       t.NUM_PLAZO AS numPlazo,
       t.NUM_FACTOR_AJUSTE_FTP AS numFactorAjusteFtpDecimal,
       CAST(t.NUM_ID_FACTOR_AJUSTE_FTP AS VARCHAR(20)) AS STR_ID,
       t.NUM_ID_PRODUCTO AS numIDProducto,
       t.NUM_ID_TIPO_TASA AS numIDTipoTasa,
       CAST(t.NUM_FACTOR_AJUSTE_FTP * 100 AS DECIMAL(9,4)) AS numFactorAjusteFtp
FROM   ADMMPP.TBL_VIV_FACTOR_AJUSTE_FTP t
JOIN   ADMMPP.TBL_PRODUCTOS c0 ON c0.NUM_ID_PRODUCTO = t.NUM_ID_PRODUCTO
JOIN   ADMMPP.TBL_TIPO_TASA_GEN c1 ON c1.NUM_ID_TIPO_TASA = t.NUM_ID_TIPO_TASA;
GO

-- VIV_016 CoR por PI Vivienda
-- Replica del DDL real para sandbox: ADMMPP.TBL_VIV_COSTO_RIESGO_PI
IF OBJECT_ID('ADMMPP.TBL_VIV_COSTO_RIESGO_PI', 'U') IS NULL
    CREATE TABLE ADMMPP.TBL_VIV_COSTO_RIESGO_PI (
        NUM_ID_COSTO_RIESGO_PI           INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_VIV_COSTO_RIESGO_PI PRIMARY KEY,
        NUM_ID_SEGMENTO                  INT NOT NULL,   -- FK logica a ADMMPP.TBL_SEGMENTOS
        NUM_ID_PRODUCTOS_TIPO_CREDITO    INT NOT NULL,   -- FK logica a ADMMPP.TBL_VIV_LINEAS_CREDITO
        NUM_RANGO_MONTO_INFERIOR         DECIMAL(18,2) NOT NULL,
        NUM_RANGO_PI_INFERIOR            DECIMAL(9,6) NOT NULL,   -- fraccion decimal (0.125 = 12,5 %)
        BLN_SUBROGACION                  BIT NOT NULL,
        NUM_ID_ESTADO_GARANTIA           INT NOT NULL,   -- FK logica a ADMMPP.TBL_VIV_ESTADOS_GARANTIAS
        NUM_COSTO_RIESGO_PI_EA           DECIMAL(9,6) NOT NULL,   -- fraccion decimal (0.125 = 12,5 %)
        STR_USUARIO_CREACION             VARCHAR(100) NOT NULL,
        DTM_FECHA_CREACION               DATETIME2(3) NOT NULL,
        CONSTRAINT UQ_VIV_COSTO_RIESGO_PI UNIQUE (NUM_ID_SEGMENTO, NUM_ID_PRODUCTOS_TIPO_CREDITO, NUM_RANGO_MONTO_INFERIOR, NUM_RANGO_PI_INFERIOR, BLN_SUBROGACION, NUM_ID_ESTADO_GARANTIA)
    );
GO

-- REPLICA DEL DDL REAL PARA SANDBOX de la vista ADMMPP.VW_VIV_COSTO_RIESGO_PI (existe en la BD real; no se crea ni modifica alli).
-- Columnas: las que cita la referencia (VIV_014) o las que lee el backend (_COLUMNS).
-- SUPUESTO: los nombres de las columnas de la vista no estan en la referencia (se usa el estilo camelCase de VW_VIV_FACTOR_AJUSTE_FTP); confirmar.
CREATE OR ALTER VIEW ADMMPP.VW_VIV_COSTO_RIESGO_PI AS
SELECT c0.STR_NOMBRE AS strSegmento,
       c1.STR_NOMBRE AS strLinea,
       t.NUM_RANGO_MONTO_INFERIOR AS numRangoMontoInferior,
       t.NUM_RANGO_PI_INFERIOR AS numRangoPiInferior,
       t.BLN_SUBROGACION AS blnSubrogacion,
       c5.STR_DESCRIPCION AS strEstadoGarantia,
       t.NUM_COSTO_RIESGO_PI_EA AS numCostoRiesgoPiEa
FROM   ADMMPP.TBL_VIV_COSTO_RIESGO_PI t
JOIN   ADMMPP.TBL_SEGMENTOS c0 ON c0.NUM_ID_SEGMENTO = t.NUM_ID_SEGMENTO
JOIN   ADMMPP.TBL_VIV_LINEAS_CREDITO c1 ON c1.NUM_ID_LINEA = t.NUM_ID_PRODUCTOS_TIPO_CREDITO
JOIN   ADMMPP.TBL_VIV_ESTADOS_GARANTIAS c5 ON c5.NUM_ID_ESTADO_GARANTIA = t.NUM_ID_ESTADO_GARANTIA;
GO

-- VIV_015 CoR por Score Vivienda
-- Replica del DDL real para sandbox: ADMMPP.TBL_VIV_COSTO_RIESGO
IF OBJECT_ID('ADMMPP.TBL_VIV_COSTO_RIESGO', 'U') IS NULL
    CREATE TABLE ADMMPP.TBL_VIV_COSTO_RIESGO (
        NUM_ID_COSTO_RIESGO              INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_VIV_COSTO_RIESGO PRIMARY KEY,
        NUM_ID_SEGMENTO                  INT NOT NULL,   -- FK logica a ADMMPP.TBL_SEGMENTOS
        NUM_ID_PRODUCTOS_TIPO_CREDITO    INT NOT NULL,   -- FK logica a ADMMPP.TBL_VIV_LINEAS_CREDITO
        NUM_RANGO_PLAZO_INFERIOR         INT NOT NULL,
        NUM_RANGO_MONTO_INFERIOR         DECIMAL(18,2) NOT NULL,
        NUM_RANGO_SCORE_INFERIOR         INT NOT NULL,
        BLN_SUBROGACION                  BIT NOT NULL,
        NUM_ID_ESTADO_GARANTIA           INT NOT NULL,   -- FK logica a ADMMPP.TBL_VIV_ESTADOS_GARANTIAS
        NUM_COSTO_RIESGO_EA              DECIMAL(9,6) NOT NULL,   -- fraccion decimal (0.125 = 12,5 %)
        STR_USUARIO_CREACION             VARCHAR(100) NOT NULL,
        DTM_FECHA_CREACION               DATETIME2(3) NOT NULL,
        CONSTRAINT UQ_VIV_COSTO_RIESGO UNIQUE (NUM_ID_SEGMENTO, NUM_ID_PRODUCTOS_TIPO_CREDITO, NUM_RANGO_PLAZO_INFERIOR, NUM_RANGO_MONTO_INFERIOR, NUM_RANGO_SCORE_INFERIOR, BLN_SUBROGACION, NUM_ID_ESTADO_GARANTIA)
    );
GO

-- REPLICA DEL DDL REAL PARA SANDBOX de la vista ADMMPP.VW_VIV_COSTO_RIESGO (existe en la BD real; no se crea ni modifica alli).
-- Columnas: las que cita la referencia (VIV_014) o las que lee el backend (_COLUMNS).
-- SUPUESTO: los nombres de las columnas de la vista no estan en la referencia (se usa el estilo camelCase de VW_VIV_FACTOR_AJUSTE_FTP); confirmar.
CREATE OR ALTER VIEW ADMMPP.VW_VIV_COSTO_RIESGO AS
SELECT c0.STR_NOMBRE AS strSegmento,
       c1.STR_NOMBRE AS strLinea,
       t.NUM_RANGO_PLAZO_INFERIOR AS numRangoPlazoInferior,
       t.NUM_RANGO_MONTO_INFERIOR AS numRangoMontoInferior,
       t.NUM_RANGO_SCORE_INFERIOR AS numRangoScoreInferior,
       t.BLN_SUBROGACION AS blnSubrogacion,
       c6.STR_DESCRIPCION AS strEstadoGarantia,
       t.NUM_COSTO_RIESGO_EA AS numCostoRiesgoEa
FROM   ADMMPP.TBL_VIV_COSTO_RIESGO t
JOIN   ADMMPP.TBL_SEGMENTOS c0 ON c0.NUM_ID_SEGMENTO = t.NUM_ID_SEGMENTO
JOIN   ADMMPP.TBL_VIV_LINEAS_CREDITO c1 ON c1.NUM_ID_LINEA = t.NUM_ID_PRODUCTOS_TIPO_CREDITO
JOIN   ADMMPP.TBL_VIV_ESTADOS_GARANTIAS c6 ON c6.NUM_ID_ESTADO_GARANTIA = t.NUM_ID_ESTADO_GARANTIA;
GO
