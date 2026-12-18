-- RÉPLICA DEL CONTRATO DOCUMENTADO PARA SANDBOX de ADMMPP_PR.SP_MERGE_VIV_FACTOR_AJUSTE_FTP (HU-VIV_014).
-- El SP REAL ya existe en la BD del banco y NO se crea ni se modifica: el backend lo llama tal cual. Este script solo existe para que el
-- sandbox pueda correr el backend sin la BD real. NO es el script del banco (no se copia; el repositorio es publico): sigue el patron
-- documentado de 14 pasos. NUNCA correr contra la BD real (CREATE OR ALTER pisaria el SP real).
-- Mensajes de duplicado (reales): 'El registro que intenta cargar ya existe para el producto <producto>' (documentado en la referencia).
-- SUPUESTO: los mensajes de los demas pasos y los nombres de las propiedades JSON que no estan en la referencia son los del patron.
-- Salida SIEMPRE una fila: ok, message, insertados, actualizados, afectados. Sin ejecutar.
--  * @items_json: propiedades PascalCase: Producto, TipoTasa, Plazo, FactorAjusteFtp, UserName, ProcessedDate.
CREATE OR ALTER PROCEDURE ADMMPP_PR.SP_MERGE_VIV_FACTOR_AJUSTE_FTP
    @items_json NVARCHAR(MAX),
    @truncate   BIT = 0   -- 1 = reemplazo total
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;
    DECLARE @msg NVARCHAR(MAX), @insertados INT = 0;

    -- 1. Validar JSON
    IF @items_json IS NULL OR ISJSON(@items_json) <> 1
    BEGIN
        SELECT CAST(0 AS BIT) AS ok, N'El contenido recibido no corresponde a un JSON válido.' AS message,
               CAST(NULL AS INT) AS insertados, CAST(NULL AS INT) AS actualizados, CAST(NULL AS INT) AS afectados;
        RETURN;
    END;

    -- 2. Staging #src (prefijo de tipo; propiedades JSON en PascalCase). Texto: NULLIF(LTRIM(RTRIM())); numeros: TRY_CONVERT;
    --    porcentajes: se quita %, la coma pasa a punto y se divide entre 100 (queda como fraccion).
    CREATE TABLE #src (
        NUM_FILA                 INT IDENTITY(1,1) NOT NULL,
        STR_PRODUCTO                     NVARCHAR(100) NULL,
        STR_TIPO_TASA                    NVARCHAR(100) NULL,
        NUM_PLAZO                        INT NULL,
        NUM_FACTOR_AJUSTE_FTP            DECIMAL(20,14) NULL,
        STR_USUARIO              NVARCHAR(100) NOT NULL,
        DTM_FECHA                DATETIME2(3)  NOT NULL
    );
    INSERT INTO #src (STR_PRODUCTO, STR_TIPO_TASA, NUM_PLAZO, NUM_FACTOR_AJUSTE_FTP, STR_USUARIO, DTM_FECHA)
    SELECT NULLIF(LTRIM(RTRIM(j.Producto)), ''),
           NULLIF(LTRIM(RTRIM(j.TipoTasa)), ''),
           TRY_CONVERT(INT, NULLIF(LTRIM(RTRIM(j.Plazo)), '')),
           CAST(TRY_CONVERT(DECIMAL(18,12), NULLIF(LTRIM(RTRIM(REPLACE(REPLACE(j.FactorAjusteFtp, '%', ''), ',', '.'))), '')) / 100.0 AS DECIMAL(20,14)),
           COALESCE(NULLIF(LTRIM(RTRIM(j.UserName)), ''), SUSER_SNAME()),
           COALESCE(TRY_CONVERT(DATETIME2(3), j.ProcessedDate), SYSDATETIME())
    FROM OPENJSON(@items_json) WITH (
        Producto NVARCHAR(100) '$.Producto',
        TipoTasa NVARCHAR(100) '$.TipoTasa',
        Plazo NVARCHAR(100) '$.Plazo',
        FactorAjusteFtp NVARCHAR(100) '$.FactorAjusteFtp',
        UserName NVARCHAR(100) '$.UserName',
        ProcessedDate NVARCHAR(40) '$.ProcessedDate'
    ) j;

    -- 3. Archivo sin registros
    IF NOT EXISTS (SELECT 1 FROM #src)
    BEGIN
        SELECT CAST(0 AS BIT) AS ok, N'No se encontraron registros para procesar.' AS message,
               CAST(NULL AS INT) AS insertados, CAST(NULL AS INT) AS actualizados, CAST(NULL AS INT) AS afectados;
        RETURN;
    END;

    -- 4. Obligatorios y tipos (el plazo debe ser > 0)
    IF EXISTS (SELECT 1 FROM #src WHERE STR_PRODUCTO IS NULL
                  OR STR_TIPO_TASA IS NULL
                  OR NUM_PLAZO IS NULL
                  OR NUM_FACTOR_AJUSTE_FTP IS NULL
                  OR NUM_PLAZO <= 0)
    BEGIN
        SELECT CAST(0 AS BIT) AS ok, N'Verifique los campos obligatorios y sus tipos: Producto, Tipo Tasa, Plazo (entero mayor a 0) y Factor Ajuste FTP (número o porcentaje).' AS message,
               CAST(NULL AS INT) AS insertados, CAST(NULL AS INT) AS actualizados, CAST(NULL AS INT) AS afectados;
        RETURN;
    END;

    -- 5. Rangos
    IF EXISTS (SELECT 1 FROM #src WHERE NUM_PLAZO < 0)
    BEGIN
        SELECT CAST(0 AS BIT) AS ok, N'El campo Plazo debe ser mayor o igual a 0.' AS message,
               CAST(NULL AS INT) AS insertados, CAST(NULL AS INT) AS actualizados, CAST(NULL AS INT) AS afectados;
        RETURN;
    END;
    IF EXISTS (SELECT 1 FROM #src WHERE NUM_FACTOR_AJUSTE_FTP < -1 OR NUM_FACTOR_AJUSTE_FTP > 1)
    BEGIN
        SELECT CAST(0 AS BIT) AS ok, N'El factor de ajuste FTP debe estar entre -100% y 100%.' AS message,
               CAST(NULL AS INT) AS insertados, CAST(NULL AS INT) AS actualizados, CAST(NULL AS INT) AS afectados;
        RETURN;
    END;

    -- 6. Mapeo a catalogos (#src_mapped): descripcion -> ID con INNER JOIN comparando UPPER(LTRIM(RTRIM(...))).
    --    Se guarda la descripcion canonica del catalogo (la que se muestra en los mensajes).
    SELECT s.NUM_FILA,
           c0.NUM_ID_PRODUCTO AS NUM_ID_PRODUCTO,
           c0.STR_DESCRIPCION AS STR_PRODUCTO,
           c1.NUM_ID_TIPO_TASA AS NUM_ID_TIPO_TASA,
           c1.STR_DSCRP_TIPO AS STR_TIPO_TASA,
           s.NUM_PLAZO,
           s.NUM_FACTOR_AJUSTE_FTP,
           s.STR_USUARIO,
           s.DTM_FECHA
    INTO #src_mapped
    FROM #src s
    JOIN ADMMPP.TBL_PRODUCTOS c0 ON UPPER(LTRIM(RTRIM(c0.STR_DESCRIPCION))) = UPPER(LTRIM(RTRIM(s.STR_PRODUCTO)))
    JOIN ADMMPP.TBL_TIPO_TASA_GEN c1 ON UPPER(LTRIM(RTRIM(c1.STR_DSCRP_TIPO))) = UPPER(LTRIM(RTRIM(s.STR_TIPO_TASA)));

    -- 7. Catalogos principales no encontrados (lista con STRING_AGG)
    SET @msg = (SELECT STRING_AGG(x.STR_PRODUCTO, N', ') FROM (SELECT DISTINCT s.STR_PRODUCTO FROM #src s
                WHERE NOT EXISTS (SELECT 1 FROM ADMMPP.TBL_PRODUCTOS c WHERE UPPER(LTRIM(RTRIM(c.STR_DESCRIPCION))) = UPPER(LTRIM(RTRIM(s.STR_PRODUCTO))))) x);
    IF @msg IS NOT NULL
    BEGIN
        SELECT CAST(0 AS BIT) AS ok, CONCAT(N'Los siguientes productos no se encuentran parametrizados: ', @msg) AS message,
               CAST(NULL AS INT) AS insertados, CAST(NULL AS INT) AS actualizados, CAST(NULL AS INT) AS afectados;
        RETURN;
    END;
    -- 8. Demas catalogos no encontrados
    SET @msg = (SELECT STRING_AGG(x.STR_TIPO_TASA, N', ') FROM (SELECT DISTINCT s.STR_TIPO_TASA FROM #src s
                WHERE NOT EXISTS (SELECT 1 FROM ADMMPP.TBL_TIPO_TASA_GEN c WHERE UPPER(LTRIM(RTRIM(c.STR_DSCRP_TIPO))) = UPPER(LTRIM(RTRIM(s.STR_TIPO_TASA))))) x);
    IF @msg IS NOT NULL
    BEGIN
        SELECT CAST(0 AS BIT) AS ok, CONCAT(N'Los siguientes tipos de tasa no se encuentran parametrizados: ', @msg) AS message,
               CAST(NULL AS INT) AS insertados, CAST(NULL AS INT) AS actualizados, CAST(NULL AS INT) AS afectados;
        RETURN;
    END;
    -- 9. Plazo por producto contra ADMMPP.TBL_PRODUCTO_PLAZOS (NUM_PLAZO concatenado con ';', separado con STRING_SPLIT)
    SET @msg = (SELECT STRING_AGG(CONCAT(x.STR_PRODUCTO, N' - plazo ', x.NUM_PLAZO), N', ')
                FROM (SELECT DISTINCT m.STR_PRODUCTO, m.NUM_PLAZO FROM #src_mapped m
                      WHERE NOT EXISTS (SELECT 1 FROM ADMMPP.TBL_PRODUCTO_PLAZOS pp
                                        CROSS APPLY STRING_SPLIT(pp.NUM_PLAZO, ';') z
                                        WHERE pp.NUM_ID_PRODUCTO = m.NUM_ID_PRODUCTO
                                          AND TRY_CONVERT(INT, LTRIM(RTRIM(z.value))) = m.NUM_PLAZO)) x);
    IF @msg IS NOT NULL
    BEGIN
        SELECT CAST(0 AS BIT) AS ok, CONCAT(N'Existen plazos que no están parametrizados para el producto: ', @msg) AS message,
               CAST(NULL AS INT) AS insertados, CAST(NULL AS INT) AS actualizados, CAST(NULL AS INT) AS afectados;
        RETURN;
    END;
    -- 10. Duplicados dentro del archivo (GROUP BY sobre la llave funcional con HAVING COUNT(*) > 1). Mensaje: mensaje del SP real de VIV_014 ('...para el producto <producto>').
    SELECT TOP (1) @msg = CONCAT(N'El registro que intenta cargar ya existe para el producto ', m.STR_PRODUCTO)
    FROM #src_mapped m
    GROUP BY m.NUM_ID_PRODUCTO, m.STR_PRODUCTO, m.NUM_ID_TIPO_TASA, m.STR_TIPO_TASA, m.NUM_PLAZO
    HAVING COUNT(*) > 1
    ORDER BY m.STR_PRODUCTO, m.STR_TIPO_TASA, m.NUM_PLAZO;
    IF @msg IS NOT NULL
    BEGIN
        SELECT CAST(0 AS BIT) AS ok, @msg AS message,
               CAST(NULL AS INT) AS insertados, CAST(NULL AS INT) AS actualizados, CAST(NULL AS INT) AS afectados;
        RETURN;
    END;
    -- 11. Duplicados contra la tabla: solo si @truncate = 0 (mismo mensaje)
    IF ISNULL(@truncate, 0) = 0
    BEGIN
        SELECT TOP (1) @msg = CONCAT(N'El registro que intenta cargar ya existe para el producto ', m.STR_PRODUCTO)
        FROM #src_mapped m
        JOIN ADMMPP.TBL_VIV_FACTOR_AJUSTE_FTP t ON t.NUM_ID_PRODUCTO = m.NUM_ID_PRODUCTO AND t.NUM_ID_TIPO_TASA = m.NUM_ID_TIPO_TASA AND t.NUM_PLAZO = m.NUM_PLAZO
        ORDER BY m.STR_PRODUCTO, m.STR_TIPO_TASA, m.NUM_PLAZO;
        IF @msg IS NOT NULL
        BEGIN
            SELECT CAST(0 AS BIT) AS ok, @msg AS message,
                   CAST(NULL AS INT) AS insertados, CAST(NULL AS INT) AS actualizados, CAST(NULL AS INT) AS afectados;
            RETURN;
        END;
    END;

    -- 12 a 14. Transaccion, insercion y salida
    BEGIN TRY
        BEGIN TRANSACTION;
        IF @truncate = 1 TRUNCATE TABLE ADMMPP.TBL_VIV_FACTOR_AJUSTE_FTP;   -- solo despues de pasar todas las validaciones

        -- 13. Insertar (NOT EXISTS sobre la misma llave)
        INSERT INTO ADMMPP.TBL_VIV_FACTOR_AJUSTE_FTP
            (NUM_ID_PRODUCTO, NUM_ID_TIPO_TASA, NUM_PLAZO, NUM_FACTOR_AJUSTE_FTP, STR_USUARIO_CREACION, DTM_FECHA_CREACION)
        SELECT m.NUM_ID_PRODUCTO, m.NUM_ID_TIPO_TASA, m.NUM_PLAZO, CAST(m.NUM_FACTOR_AJUSTE_FTP AS DECIMAL(9,6)), m.STR_USUARIO, m.DTM_FECHA
        FROM #src_mapped m
        WHERE NOT EXISTS (SELECT 1 FROM ADMMPP.TBL_VIV_FACTOR_AJUSTE_FTP t WHERE t.NUM_ID_PRODUCTO = m.NUM_ID_PRODUCTO AND t.NUM_ID_TIPO_TASA = m.NUM_ID_TIPO_TASA AND t.NUM_PLAZO = m.NUM_PLAZO);
        SET @insertados = @@ROWCOUNT;
        COMMIT TRANSACTION;

        -- 14. Salida de exito
        SELECT CAST(1 AS BIT) AS ok, CAST(NULL AS NVARCHAR(4000)) AS message,
               @insertados AS insertados, 0 AS actualizados, @insertados AS afectados;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
        SELECT CAST(0 AS BIT) AS ok, ERROR_MESSAGE() AS message,
               CAST(NULL AS INT) AS insertados, CAST(NULL AS INT) AS actualizados, CAST(NULL AS INT) AS afectados;
    END CATCH
END;
GO
