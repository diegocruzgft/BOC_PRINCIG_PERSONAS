-- VIV_014 Factor Ajuste FTP Vivienda (Ola 2, SF-216). GENERADO por tools/generar_sql.py desde las clases del backend; no editar a mano.
-- Tipo de parametro NUEVO (misma decision que el piloto VIV_018; pendiente de confirmar por las personas). Sin ejecutar.
IF OBJECT_ID('ADMMPP.TBL_VIV_FACTOR_AJUSTE_FTP', 'U') IS NULL
    CREATE TABLE ADMMPP.TBL_VIV_FACTOR_AJUSTE_FTP (
        STR_PRODUCTO               VARCHAR(100) NOT NULL,
        STR_TIPO_TASA              VARCHAR(100) NOT NULL,
        NUM_PLAZO                  INT NOT NULL,
        NUM_FACTOR_AJUSTE_FTP      DECIMAL(9,4) NOT NULL,   -- fraccion decimal (0.125 = 12,5 %)
        DTM_FECHA_CARGUE           DATETIME2(0) NOT NULL,   -- UTC (ultimo cargue o edicion manual)
        STR_USUARIO_CARGUE         VARCHAR(100) NOT NULL,
        CONSTRAINT PK_VIV_FACTOR_AJUSTE_FTP PRIMARY KEY (STR_PRODUCTO, STR_TIPO_TASA, NUM_PLAZO),
        CONSTRAINT CK_VIV_FACTOR_AJUSTE_FTP_PLAZO CHECK (NUM_PLAZO >= 0),
        CONSTRAINT CK_VIV_FACTOR_AJUSTE_FTP_FAF CHECK (NUM_FACTOR_AJUSTE_FTP BETWEEN -1 AND 1),
        CONSTRAINT FK_VIV_FACTOR_AJUSTE_FTP_PRDCT FOREIGN KEY (STR_PRODUCTO) REFERENCES ADMMPP.TBL_PRODUCTOS (STR_NOMBRE),
        CONSTRAINT FK_VIV_FACTOR_AJUSTE_FTP_TP_TS FOREIGN KEY (STR_TIPO_TASA) REFERENCES ADMMPP.TBL_VIV_TIPOS_TASA (STR_NOMBRE)
    );
-- El plazo no lleva FK: TBL_VIV_PRODUCTO_PLAZOS tiene como llave STR_PRODUCTO + NUM_PLAZO; se valida en el procedimiento.
GO

-- Vista de la grilla (VIV_014). Estandar MPP: en ADMMPP_PR, sin TOP ni ORDER BY (sin limite de filas). El orden de la HU
-- (STR_PRODUCTO ASC, STR_TIPO_TASA ASC, NUM_PLAZO ASC) lo aplica el repositorio al consultarla. Sin ejecutar.
CREATE OR ALTER VIEW ADMMPP_PR.VW_VIV_FACTOR_AJUSTE_FTP AS
SELECT STR_PRODUCTO, STR_TIPO_TASA, NUM_PLAZO, NUM_FACTOR_AJUSTE_FTP, DTM_FECHA_CARGUE, STR_USUARIO_CARGUE
FROM   ADMMPP.TBL_VIV_FACTOR_AJUSTE_FTP;
GO

-- Nombres: AUDITORIA -> AUD (el nombre completo supera 30); RECHAZO -> RCHZ y sin MERGE en el SP de rechazo (solo inserta una fila).
-- Auditoria de cargues y ediciones. ESTRUCTURA PROPUESTA (el DDL real de TBL_CONFIG_AUDITORIA_PARAMETROS no esta en Kora).
IF OBJECT_ID('ADMMPP.TBL_VIV_AUD_FACTOR_AJUSTE_FTP', 'U') IS NULL
    CREATE TABLE ADMMPP.TBL_VIV_AUD_FACTOR_AJUSTE_FTP (
        NUM_ID_AUDITORIA         BIGINT IDENTITY(1,1) NOT NULL CONSTRAINT PK_VIV_AUD_FACTOR_AJUSTE_FTP PRIMARY KEY,
        DTM_FECHA_HORA           DATETIME2(0)  NOT NULL,            -- UTC
        STR_USUARIO              VARCHAR(100)  NOT NULL,
        STR_RESULTADO            VARCHAR(10)   NOT NULL CONSTRAINT CK_VIV_AUD_FACTOR_AJUSTE_FTP CHECK (STR_RESULTADO IN ('EXITOSO', 'RECHAZADO', 'EDICION')),
        STR_NOMBRE_ARCHIVO       VARCHAR(260)  NULL,
        NUM_REGISTROS_NUEVOS     INT           NULL,
        NUM_REGISTROS_ANTERIORES INT           NULL,
        STR_DETALLE              NVARCHAR(2000) NULL                -- errores (rechazo) o valor anterior y nuevo (edicion)
    );
GO
-- SP por alinear con SP_MERGE_VIV_FACTOR_AJUSTE_FTP (su script real NO esta disponible; solo se sigue el patron
-- SP_MERGE_<...>: JSON/OPENJSON, XACT_ABORT, transaccion, THROW). El SP de VIV_014 es la referencia de la Ola 2.
-- Registra un cargue rechazado en la auditoria (no toca ADMMPP.TBL_VIV_FACTOR_AJUSTE_FTP). Estructura propuesta. Sin ejecutar.
CREATE OR ALTER PROCEDURE ADMMPP_PR.SP_RCHZ_VIV_FACTOR_AJUSTE_FTP
    @USUARIO VARCHAR(100), @NOMBRE_ARCHIVO VARCHAR(260) = NULL, @DETALLE NVARCHAR(2000) = NULL
AS
BEGIN
    SET NOCOUNT ON;
    INSERT INTO ADMMPP.TBL_VIV_AUD_FACTOR_AJUSTE_FTP (DTM_FECHA_HORA, STR_USUARIO, STR_RESULTADO, STR_NOMBRE_ARCHIVO, STR_DETALLE)
    VALUES (SYSUTCDATETIME(), @USUARIO, 'RECHAZADO', @NOMBRE_ARCHIVO, LEFT(@DETALLE, 2000));
END;
GO

-- SP por alinear con SP_MERGE_VIV_FACTOR_AJUSTE_FTP (su script real NO esta disponible; solo se sigue el patron
-- SP_MERGE_<...>: JSON/OPENJSON, XACT_ABORT, transaccion, THROW). El SP de VIV_014 es la referencia de la Ola 2.
-- ESTE es el SP de referencia de la Ola 2: los demas SP_MERGE_VIV_* siguen su patron.
-- Cargue masivo de VIV_014 con REEMPLAZO TOTAL, todo o nada (una transaccion). Entrada: JSON (OPENJSON).
-- Formato (claves = columnas fisicas): [{"STR_PRODUCTO":"..", "STR_TIPO_TASA":"..", "NUM_PLAZO":0, "NUM_FACTOR_AJUSTE_FTP":0.1}, ...]
-- Patron de los SP_MERGE_* segun Kora; el codigo real NO esta disponible: este es codigo propio del sandbox. Sin ejecutar.
-- Revalida en la base (catalogos, duplicados, rangos) como defensa; el caso de uso Python ya valido y da los mensajes finales.
CREATE OR ALTER PROCEDURE ADMMPP_PR.SP_MERGE_VIV_FACTOR_AJUSTE_FTP
    @JSON           NVARCHAR(MAX),
    @USUARIO        VARCHAR(100),
    @NOMBRE_ARCHIVO VARCHAR(260) = NULL
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;
    DECLARE @msg NVARCHAR(2048), @ahora DATETIME2(0) = SYSUTCDATETIME(), @anteriores INT, @nuevos INT;
    BEGIN TRY
        IF @JSON IS NULL OR ISJSON(@JSON) <> 1 THROW 50001, 'El contenido a cargar no es un JSON valido.', 1;

        CREATE TABLE #NUEVO (
            STR_PRODUCTO VARCHAR(100) NOT NULL,
            STR_TIPO_TASA VARCHAR(100) NOT NULL,
            NUM_PLAZO INT NOT NULL,
            NUM_FACTOR_AJUSTE_FTP DECIMAL(9,4) NOT NULL);
        INSERT INTO #NUEVO
        SELECT STR_PRODUCTO, STR_TIPO_TASA, NUM_PLAZO, NUM_FACTOR_AJUSTE_FTP
        FROM OPENJSON(@JSON) WITH (STR_PRODUCTO VARCHAR(100) '$.STR_PRODUCTO', STR_TIPO_TASA VARCHAR(100) '$.STR_TIPO_TASA', NUM_PLAZO INT '$.NUM_PLAZO', NUM_FACTOR_AJUSTE_FTP DECIMAL(9,4) '$.NUM_FACTOR_AJUSTE_FTP');
        SET @nuevos = (SELECT COUNT(*) FROM #NUEVO);
        IF @nuevos = 0 THROW 50002, 'El archivo no trae registros.', 1;

        IF EXISTS (SELECT 1 FROM #NUEVO WHERE NUM_PLAZO < 0 OR NUM_FACTOR_AJUSTE_FTP < -1 OR NUM_FACTOR_AJUSTE_FTP > 1)
            THROW 50003, 'Hay valores fuera de rango.', 1;
        SELECT TOP (1) @msg = CONCAT('El registro que intenta cargar ya existe para la llave ', CAST(STR_PRODUCTO AS VARCHAR(100)), ' - ', CAST(STR_TIPO_TASA AS VARCHAR(100)), ' - ', CAST(NUM_PLAZO AS VARCHAR(100)))
        FROM #NUEVO GROUP BY STR_PRODUCTO, STR_TIPO_TASA, NUM_PLAZO HAVING COUNT(*) > 1
        ORDER BY STR_PRODUCTO, STR_TIPO_TASA, NUM_PLAZO;
        IF @msg IS NOT NULL THROW 50004, @msg, 1;   -- mensaje S0 (pendiente de validacion del negocio)
        -- Catalogos contra las tablas (no listas fijas)
        IF EXISTS (SELECT 1 FROM #NUEVO n WHERE NOT EXISTS (SELECT 1 FROM ADMMPP.TBL_PRODUCTOS x WHERE x.STR_NOMBRE = n.STR_PRODUCTO AND x.BLN_ACTIVO = 1))
            THROW 50005, 'Hay valores de STR_PRODUCTO que no existen en TBL_PRODUCTOS.', 1;
        IF EXISTS (SELECT 1 FROM #NUEVO n WHERE NOT EXISTS (SELECT 1 FROM ADMMPP.TBL_VIV_TIPOS_TASA x WHERE x.STR_NOMBRE = n.STR_TIPO_TASA AND x.BLN_ACTIVO = 1))
            THROW 50006, 'Hay valores de STR_TIPO_TASA que no existen en TBL_VIV_TIPOS_TASA.', 1;
        IF EXISTS (SELECT 1 FROM #NUEVO n WHERE NOT EXISTS (SELECT 1 FROM ADMMPP.TBL_VIV_PRODUCTO_PLAZOS p
                   WHERE p.STR_PRODUCTO = n.STR_PRODUCTO AND p.NUM_PLAZO = n.NUM_PLAZO AND p.BLN_ACTIVO = 1))
            THROW 50007, 'Hay plazos que no existen en TBL_VIV_PRODUCTO_PLAZOS para su producto.', 1;

        BEGIN TRANSACTION;
            SET @anteriores = (SELECT COUNT(*) FROM ADMMPP.TBL_VIV_FACTOR_AJUSTE_FTP);
            DELETE FROM ADMMPP.TBL_VIV_FACTOR_AJUSTE_FTP;
            -- Se guarda la escritura canonica del catalogo (la colacion por defecto no distingue mayusculas)
            INSERT INTO ADMMPP.TBL_VIV_FACTOR_AJUSTE_FTP
                (STR_PRODUCTO, STR_TIPO_TASA, NUM_PLAZO, NUM_FACTOR_AJUSTE_FTP, DTM_FECHA_CARGUE, STR_USUARIO_CARGUE)
            SELECT x0.STR_NOMBRE, x1.STR_NOMBRE, n.NUM_PLAZO, n.NUM_FACTOR_AJUSTE_FTP, @ahora, @USUARIO
            FROM #NUEVO n
            JOIN ADMMPP.TBL_PRODUCTOS x0 ON x0.STR_NOMBRE = n.STR_PRODUCTO
            JOIN ADMMPP.TBL_VIV_TIPOS_TASA x1 ON x1.STR_NOMBRE = n.STR_TIPO_TASA;
            INSERT INTO ADMMPP.TBL_VIV_AUD_FACTOR_AJUSTE_FTP
                (DTM_FECHA_HORA, STR_USUARIO, STR_RESULTADO, STR_NOMBRE_ARCHIVO, NUM_REGISTROS_NUEVOS, NUM_REGISTROS_ANTERIORES)
            VALUES (@ahora, @USUARIO, 'EXITOSO', @NOMBRE_ARCHIVO, @nuevos, @anteriores);
        COMMIT TRANSACTION;

        SELECT @nuevos AS NUM_REGISTROS_CARGADOS, @anteriores AS NUM_REGISTROS_REEMPLAZADOS, @ahora AS DTM_FECHA_CARGUE;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;   -- todo o nada: la tabla queda como estaba
        THROW;
    END CATCH
END;
GO

-- Edicion manual de UN registro existente de VIV_014 (CA6, S014-2: solo actualiza; no crea ni elimina). Campos editables:
-- NUM_FACTOR_AJUSTE_FTP. La llave identifica el registro y no se modifica. Las mismas validaciones de rango que el cargue.
-- Queda en la auditoria con valor anterior y nuevo (S014-3: un nuevo Excel reemplaza todo, la auditoria conserva el historial).
-- Nombre SP_CRUD_VIV_*: familia SP_CRUD_* del backend real (edicion); aqui solo actualiza.
-- SP por alinear con SP_MERGE_VIV_FACTOR_AJUSTE_FTP (su script real NO esta disponible; solo se sigue el patron
-- SP_MERGE_<...>: JSON/OPENJSON, XACT_ABORT, transaccion, THROW). El SP de VIV_014 es la referencia de la Ola 2.
CREATE OR ALTER PROCEDURE ADMMPP_PR.SP_CRUD_VIV_FACTOR_AJUSTE_FTP
    @JSON    NVARCHAR(MAX),     -- {"CLAVE": {...llave...}, "CAMBIOS": {...campos editables...}}
    @USUARIO VARCHAR(100)
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;
    DECLARE @ahora DATETIME2(0) = SYSUTCDATETIME(), @detalle NVARCHAR(2000),
        @k_producto VARCHAR(100) = TRY_CAST(JSON_VALUE(@JSON, '$.CLAVE.STR_PRODUCTO') AS VARCHAR(100)),
        @k_tipo_tasa VARCHAR(100) = TRY_CAST(JSON_VALUE(@JSON, '$.CLAVE.STR_TIPO_TASA') AS VARCHAR(100)),
        @k_plazo INT = TRY_CAST(JSON_VALUE(@JSON, '$.CLAVE.NUM_PLAZO') AS INT),
        @n_factor_ajuste_ftp DECIMAL(9,4) = TRY_CAST(JSON_VALUE(@JSON, '$.CAMBIOS.NUM_FACTOR_AJUSTE_FTP') AS DECIMAL(9,4));
    BEGIN TRY
        IF @JSON IS NULL OR ISJSON(@JSON) <> 1 THROW 50001, 'El contenido no es un JSON valido.', 1;
        IF @n_factor_ajuste_ftp IS NULL OR @n_factor_ajuste_ftp < -1 OR @n_factor_ajuste_ftp > 1 THROW 50003, 'Valor fuera de rango o ausente.', 1;
        BEGIN TRANSACTION;
            SELECT @detalle = 'factor_ajuste_ftp: ' + CONVERT(VARCHAR(20), NUM_FACTOR_AJUSTE_FTP) + ' -> ' + CONVERT(VARCHAR(20), @n_factor_ajuste_ftp) + '' FROM ADMMPP.TBL_VIV_FACTOR_AJUSTE_FTP WHERE STR_PRODUCTO = @k_producto AND STR_TIPO_TASA = @k_tipo_tasa AND NUM_PLAZO = @k_plazo;
            IF @detalle IS NULL THROW 50020, 'El registro no existe: no se crean registros a mano.', 1;
            UPDATE ADMMPP.TBL_VIV_FACTOR_AJUSTE_FTP SET NUM_FACTOR_AJUSTE_FTP = @n_factor_ajuste_ftp, DTM_FECHA_CARGUE = @ahora, STR_USUARIO_CARGUE = @USUARIO WHERE STR_PRODUCTO = @k_producto AND STR_TIPO_TASA = @k_tipo_tasa AND NUM_PLAZO = @k_plazo;
            INSERT INTO ADMMPP.TBL_VIV_AUD_FACTOR_AJUSTE_FTP (DTM_FECHA_HORA, STR_USUARIO, STR_RESULTADO, STR_DETALLE) VALUES (@ahora, @USUARIO, 'EDICION', @detalle);
        COMMIT TRANSACTION;
        SELECT @ahora AS DTM_FECHA_ACTUALIZACION;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
        THROW;
    END CATCH
END;
GO
