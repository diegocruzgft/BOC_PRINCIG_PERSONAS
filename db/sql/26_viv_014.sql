-- VIV_014 Factor Ajuste FTP Vivienda (Ola 2, SF-216). GENERADO por tools/generar_sql.py desde backend/mpp_opex/specs.py; no editar a mano.
-- Tipo de parametro NUEVO (misma decision que el piloto VIV_018; pendiente de confirmar por las personas). Sin ejecutar.
IF OBJECT_ID('ADMMPP.TBL_FACTOR_AJUSTE_FTP_VIVIENDA', 'U') IS NULL
    CREATE TABLE ADMMPP.TBL_FACTOR_AJUSTE_FTP_VIVIENDA (
        PRODUCTO                 VARCHAR(100) NOT NULL,
        TIPO_TASA                VARCHAR(100) NOT NULL,
        PLAZO                    INT NOT NULL,
        FACTOR_AJUSTE_FTP        DECIMAL(9,4) NOT NULL,   -- fraccion decimal (0.125 = 12,5 %)
        FECHA_CARGUE             DATETIME2(0) NOT NULL,   -- UTC (ultimo cargue o edicion manual)
        USUARIO_CARGUE           VARCHAR(100) NOT NULL,
        CONSTRAINT PK_TBL_FACTOR_AJUSTE_FTP_VIVIENDA PRIMARY KEY (PRODUCTO, TIPO_TASA, PLAZO),
        CONSTRAINT CK_VIV014_PLAZO CHECK (PLAZO >= 0),
        CONSTRAINT CK_VIV014_FACTOR_AJUSTE_FTP CHECK (FACTOR_AJUSTE_FTP BETWEEN -1 AND 1),
        CONSTRAINT FK_VIV014_PRODUCTO FOREIGN KEY (PRODUCTO) REFERENCES ADMMPP.PRODUCTOS (NOMBRE),
        CONSTRAINT FK_VIV014_TIPO_TASA FOREIGN KEY (TIPO_TASA) REFERENCES ADMMPP.TIPOS_TASA (NOMBRE)
    );
-- El plazo no lleva FK: PRODUCTO_PLAZOS tiene como llave PRODUCTO + PLAZO; se valida en el procedimiento.
GO

-- Vista de la grilla (VIV_014). Orden de la HU; OJO: ORDER BY en una vista solo es valido con TOP y SQL Server NO
-- garantiza ese orden al consultarla: el adaptador (y cualquier consumidor) repite el ORDER BY. Sin ejecutar.
CREATE OR ALTER VIEW ADMMPP.VW_FACTOR_AJUSTE_FTP_VIVIENDA AS
SELECT TOP (100) PERCENT
       PRODUCTO, TIPO_TASA, PLAZO, FACTOR_AJUSTE_FTP, FECHA_CARGUE, USUARIO_CARGUE
FROM   ADMMPP.TBL_FACTOR_AJUSTE_FTP_VIVIENDA
ORDER BY PRODUCTO ASC, TIPO_TASA ASC, PLAZO ASC;
GO

-- Auditoria de cargues y ediciones. ESTRUCTURA PROPUESTA (el DDL real de TBL_CONFIG_AUDITORIA_PARAMETROS no esta en Kora).
IF OBJECT_ID('ADMMPP.TBL_AUDITORIA_FACTOR_AJUSTE_FTP_VIVIENDA', 'U') IS NULL
    CREATE TABLE ADMMPP.TBL_AUDITORIA_FACTOR_AJUSTE_FTP_VIVIENDA (
        ID_AUDITORIA         BIGINT IDENTITY(1,1) NOT NULL CONSTRAINT PK_AUD_VIV014 PRIMARY KEY,
        FECHA_HORA           DATETIME2(0)  NOT NULL,            -- UTC
        USUARIO              VARCHAR(100)  NOT NULL,
        RESULTADO            VARCHAR(10)   NOT NULL CONSTRAINT CK_AUD_VIV014_RES CHECK (RESULTADO IN ('EXITOSO', 'RECHAZADO', 'EDICION')),
        NOMBRE_ARCHIVO       VARCHAR(260)  NULL,
        REGISTROS_NUEVOS     INT           NULL,
        REGISTROS_ANTERIORES INT           NULL,
        DETALLE              NVARCHAR(2000) NULL                -- errores (rechazo) o valor anterior y nuevo (edicion)
    );
GO
CREATE OR ALTER PROCEDURE ADMMPP_PR.SP_AUDITAR_RECHAZO_FACTOR_AJUSTE_FTP_VIVIENDA
    @USUARIO VARCHAR(100), @NOMBRE_ARCHIVO VARCHAR(260) = NULL, @DETALLE NVARCHAR(2000) = NULL
AS
BEGIN
    SET NOCOUNT ON;
    INSERT INTO ADMMPP.TBL_AUDITORIA_FACTOR_AJUSTE_FTP_VIVIENDA (FECHA_HORA, USUARIO, RESULTADO, NOMBRE_ARCHIVO, DETALLE)
    VALUES (SYSUTCDATETIME(), @USUARIO, 'RECHAZADO', @NOMBRE_ARCHIVO, LEFT(@DETALLE, 2000));
END;
GO

-- Cargue masivo de VIV_014 con REEMPLAZO TOTAL, todo o nada (una transaccion). Entrada: JSON (OPENJSON).
-- Formato: [{"PRODUCTO":"..", "TIPO_TASA":"..", "PLAZO":0, "FACTOR_AJUSTE_FTP":0.1}, ...]
-- Patron de los SP_MERGE_* segun Kora; el codigo real NO esta disponible: este es codigo propio del sandbox. Sin ejecutar.
-- Revalida en la base (catalogos, duplicados, rangos) como defensa; el caso de uso Python ya valido y da los mensajes finales.
CREATE OR ALTER PROCEDURE ADMMPP_PR.SP_MERGE_FACTOR_AJUSTE_FTP_VIVIENDA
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
            PRODUCTO VARCHAR(100) NOT NULL,
            TIPO_TASA VARCHAR(100) NOT NULL,
            PLAZO INT NOT NULL,
            FACTOR_AJUSTE_FTP DECIMAL(9,4) NOT NULL);
        INSERT INTO #NUEVO
        SELECT PRODUCTO, TIPO_TASA, PLAZO, FACTOR_AJUSTE_FTP
        FROM OPENJSON(@JSON) WITH (PRODUCTO VARCHAR(100) '$.PRODUCTO', TIPO_TASA VARCHAR(100) '$.TIPO_TASA', PLAZO INT '$.PLAZO', FACTOR_AJUSTE_FTP DECIMAL(9,4) '$.FACTOR_AJUSTE_FTP');
        SET @nuevos = (SELECT COUNT(*) FROM #NUEVO);
        IF @nuevos = 0 THROW 50002, 'El archivo no trae registros.', 1;

        IF EXISTS (SELECT 1 FROM #NUEVO WHERE PLAZO < 0 OR FACTOR_AJUSTE_FTP < -1 OR FACTOR_AJUSTE_FTP > 1)
            THROW 50003, 'Hay valores fuera de rango.', 1;
        SELECT TOP (1) @msg = CONCAT('El registro que intenta cargar ya existe para la llave ', CAST(PRODUCTO AS VARCHAR(100)), ' - ', CAST(TIPO_TASA AS VARCHAR(100)), ' - ', CAST(PLAZO AS VARCHAR(100)))
        FROM #NUEVO GROUP BY PRODUCTO, TIPO_TASA, PLAZO HAVING COUNT(*) > 1
        ORDER BY PRODUCTO, TIPO_TASA, PLAZO;
        IF @msg IS NOT NULL THROW 50004, @msg, 1;   -- mensaje S0 (pendiente de validacion del negocio)
        -- Catalogos contra las tablas (no listas fijas)
        IF EXISTS (SELECT 1 FROM #NUEVO n WHERE NOT EXISTS (SELECT 1 FROM ADMMPP.PRODUCTOS x WHERE x.NOMBRE = n.PRODUCTO AND x.ACTIVO = 1))
            THROW 50005, 'Hay valores de PRODUCTO que no existen en PRODUCTOS.', 1;
        IF EXISTS (SELECT 1 FROM #NUEVO n WHERE NOT EXISTS (SELECT 1 FROM ADMMPP.TIPOS_TASA x WHERE x.NOMBRE = n.TIPO_TASA AND x.ACTIVO = 1))
            THROW 50006, 'Hay valores de TIPO_TASA que no existen en TIPO TASA.', 1;
        IF EXISTS (SELECT 1 FROM #NUEVO n WHERE NOT EXISTS (SELECT 1 FROM ADMMPP.PRODUCTO_PLAZOS p
                   WHERE p.PRODUCTO = n.PRODUCTO AND p.PLAZO = n.PLAZO AND p.ACTIVO = 1))
            THROW 50007, 'Hay plazos que no existen en PRODUCTO_PLAZOS para su producto.', 1;

        BEGIN TRANSACTION;
            SET @anteriores = (SELECT COUNT(*) FROM ADMMPP.TBL_FACTOR_AJUSTE_FTP_VIVIENDA);
            DELETE FROM ADMMPP.TBL_FACTOR_AJUSTE_FTP_VIVIENDA;
            -- Se guarda la escritura canonica del catalogo (la colacion por defecto no distingue mayusculas)
            INSERT INTO ADMMPP.TBL_FACTOR_AJUSTE_FTP_VIVIENDA
                (PRODUCTO, TIPO_TASA, PLAZO, FACTOR_AJUSTE_FTP, FECHA_CARGUE, USUARIO_CARGUE)
            SELECT x0.NOMBRE, x1.NOMBRE, n.PLAZO, n.FACTOR_AJUSTE_FTP, @ahora, @USUARIO
            FROM #NUEVO n
            JOIN ADMMPP.PRODUCTOS x0 ON x0.NOMBRE = n.PRODUCTO
            JOIN ADMMPP.TIPOS_TASA x1 ON x1.NOMBRE = n.TIPO_TASA;
            INSERT INTO ADMMPP.TBL_AUDITORIA_FACTOR_AJUSTE_FTP_VIVIENDA
                (FECHA_HORA, USUARIO, RESULTADO, NOMBRE_ARCHIVO, REGISTROS_NUEVOS, REGISTROS_ANTERIORES)
            VALUES (@ahora, @USUARIO, 'EXITOSO', @NOMBRE_ARCHIVO, @nuevos, @anteriores);
        COMMIT TRANSACTION;

        SELECT @nuevos AS REGISTROS_CARGADOS, @anteriores AS REGISTROS_REEMPLAZADOS, @ahora AS FECHA_CARGUE;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;   -- todo o nada: la tabla queda como estaba
        THROW;
    END CATCH
END;
GO

-- Edicion manual de UN registro existente de VIV_014 (CA6, S014-2: solo actualiza; no crea ni elimina). Campos editables:
-- FACTOR_AJUSTE_FTP. La llave identifica el registro y no se modifica. Las mismas validaciones de rango que el cargue.
-- Queda en la auditoria con valor anterior y nuevo (S014-3: un nuevo Excel reemplaza todo, la auditoria conserva el historial).
CREATE OR ALTER PROCEDURE ADMMPP_PR.SP_ACTUALIZAR_FACTOR_AJUSTE_FTP_VIVIENDA
    @JSON    NVARCHAR(MAX),     -- {"CLAVE": {...llave...}, "CAMBIOS": {...campos editables...}}
    @USUARIO VARCHAR(100)
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;
    DECLARE @ahora DATETIME2(0) = SYSUTCDATETIME(), @detalle NVARCHAR(2000),
        @k_producto VARCHAR(100) = TRY_CAST(JSON_VALUE(@JSON, '$.CLAVE.PRODUCTO') AS VARCHAR(100)),
        @k_tipo_tasa VARCHAR(100) = TRY_CAST(JSON_VALUE(@JSON, '$.CLAVE.TIPO_TASA') AS VARCHAR(100)),
        @k_plazo INT = TRY_CAST(JSON_VALUE(@JSON, '$.CLAVE.PLAZO') AS INT),
        @n_factor_ajuste_ftp DECIMAL(9,4) = TRY_CAST(JSON_VALUE(@JSON, '$.CAMBIOS.FACTOR_AJUSTE_FTP') AS DECIMAL(9,4));
    BEGIN TRY
        IF @JSON IS NULL OR ISJSON(@JSON) <> 1 THROW 50001, 'El contenido no es un JSON valido.', 1;
        IF @n_factor_ajuste_ftp IS NULL OR @n_factor_ajuste_ftp < -1 OR @n_factor_ajuste_ftp > 1 THROW 50003, 'Valor fuera de rango o ausente.', 1;
        BEGIN TRANSACTION;
            SELECT @detalle = 'factor_ajuste_ftp: ' + CONVERT(VARCHAR(20), FACTOR_AJUSTE_FTP) + ' -> ' + CONVERT(VARCHAR(20), @n_factor_ajuste_ftp) + '' FROM ADMMPP.TBL_FACTOR_AJUSTE_FTP_VIVIENDA WHERE PRODUCTO = @k_producto AND TIPO_TASA = @k_tipo_tasa AND PLAZO = @k_plazo;
            IF @detalle IS NULL THROW 50020, 'El registro no existe: no se crean registros a mano.', 1;
            UPDATE ADMMPP.TBL_FACTOR_AJUSTE_FTP_VIVIENDA SET FACTOR_AJUSTE_FTP = @n_factor_ajuste_ftp, FECHA_CARGUE = @ahora, USUARIO_CARGUE = @USUARIO WHERE PRODUCTO = @k_producto AND TIPO_TASA = @k_tipo_tasa AND PLAZO = @k_plazo;
            INSERT INTO ADMMPP.TBL_AUDITORIA_FACTOR_AJUSTE_FTP_VIVIENDA (FECHA_HORA, USUARIO, RESULTADO, DETALLE) VALUES (@ahora, @USUARIO, 'EDICION', @detalle);
        COMMIT TRANSACTION;
        SELECT @ahora AS FECHA_ACTUALIZACION;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
        THROW;
    END CATCH
END;
GO
