-- RÉPLICA DEL CONTRATO DOCUMENTADO PARA SANDBOX de ADMMPP_PR.SP_MERGE_VIV_COSTO_RIESGO (HU-VIV_015).
-- El SP REAL ya existe en la BD del banco y NO se crea ni se modifica: el backend lo llama tal cual. Este script solo existe para que el
-- sandbox pueda correr el backend sin la BD real. NO es el script del banco (no se copia; el repositorio es publico): sigue el patron
-- documentado de 14 pasos. NUNCA correr contra la BD real (CREATE OR ALTER pisaria el SP real).
-- Mensajes de duplicado (reales): formato S0 v2 documentado en la referencia (Segmento=..., Línea=..., Plazo=..., Monto=..., Score=..., Subrogación=..., Estado=...).
-- SUPUESTO: los mensajes de los demas pasos y los nombres de las propiedades JSON que no estan en la referencia son los del patron.
-- Salida SIEMPRE una fila: ok, message, insertados, actualizados, afectados. Sin ejecutar.
--  * @items_json: propiedades PascalCase: Segmento, Linea, RangoPlazoInferior, RangoMontoInferior, RangoScoreInferior, Subrogacion, EstadoGarantia, CorScoreEa, UserName, ProcessedDate.
CREATE OR ALTER PROCEDURE ADMMPP_PR.SP_MERGE_VIV_COSTO_RIESGO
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
        STR_SEGMENTO                     NVARCHAR(100) NULL,
        STR_LINEA                        NVARCHAR(100) NULL,
        NUM_RANGO_PLAZO_INFERIOR         INT NULL,
        NUM_RANGO_MONTO_INFERIOR         BIGINT NULL,
        NUM_RANGO_SCORE_INFERIOR         INT NULL,
        BLN_SUBROGACION                  BIT NULL,
        STR_ESTADO_GARANTIA              NVARCHAR(100) NULL,
        NUM_COSTO_RIESGO_EA              DECIMAL(20,14) NULL,
        STR_USUARIO              NVARCHAR(100) NOT NULL,
        DTM_FECHA                DATETIME2(3)  NOT NULL
    );
    INSERT INTO #src (STR_SEGMENTO, STR_LINEA, NUM_RANGO_PLAZO_INFERIOR, NUM_RANGO_MONTO_INFERIOR, NUM_RANGO_SCORE_INFERIOR, BLN_SUBROGACION, STR_ESTADO_GARANTIA, NUM_COSTO_RIESGO_EA, STR_USUARIO, DTM_FECHA)
    SELECT NULLIF(LTRIM(RTRIM(j.Segmento)), ''),
           NULLIF(LTRIM(RTRIM(j.Linea)), ''),
           TRY_CONVERT(INT, NULLIF(LTRIM(RTRIM(j.RangoPlazoInferior)), '')),
           TRY_CONVERT(BIGINT, NULLIF(LTRIM(RTRIM(j.RangoMontoInferior)), '')),
           TRY_CONVERT(INT, NULLIF(LTRIM(RTRIM(j.RangoScoreInferior)), '')),
           CASE UPPER(LTRIM(RTRIM(j.Subrogacion))) WHEN N'TRUE' THEN 1 WHEN N'1' THEN 1 WHEN N'SI' THEN 1 WHEN N'SÍ' THEN 1 WHEN N'FALSE' THEN 0 WHEN N'0' THEN 0 WHEN N'NO' THEN 0 END,
           NULLIF(LTRIM(RTRIM(j.EstadoGarantia)), ''),
           CAST(TRY_CONVERT(DECIMAL(18,12), NULLIF(LTRIM(RTRIM(REPLACE(REPLACE(j.CorScoreEa, '%', ''), ',', '.'))), '')) / 100.0 AS DECIMAL(20,14)),
           COALESCE(NULLIF(LTRIM(RTRIM(j.UserName)), ''), SUSER_SNAME()),
           COALESCE(TRY_CONVERT(DATETIME2(3), j.ProcessedDate), SYSDATETIME())
    FROM OPENJSON(@items_json) WITH (
        Segmento NVARCHAR(100) '$.Segmento',
        Linea NVARCHAR(100) '$.Linea',
        RangoPlazoInferior NVARCHAR(100) '$.RangoPlazoInferior',
        RangoMontoInferior NVARCHAR(100) '$.RangoMontoInferior',
        RangoScoreInferior NVARCHAR(100) '$.RangoScoreInferior',
        Subrogacion NVARCHAR(100) '$.Subrogacion',
        EstadoGarantia NVARCHAR(100) '$.EstadoGarantia',
        CorScoreEa NVARCHAR(100) '$.CorScoreEa',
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
    IF EXISTS (SELECT 1 FROM #src WHERE STR_SEGMENTO IS NULL
                  OR STR_LINEA IS NULL
                  OR NUM_RANGO_PLAZO_INFERIOR IS NULL
                  OR NUM_RANGO_MONTO_INFERIOR IS NULL
                  OR NUM_RANGO_SCORE_INFERIOR IS NULL
                  OR BLN_SUBROGACION IS NULL
                  OR STR_ESTADO_GARANTIA IS NULL
                  OR NUM_COSTO_RIESGO_EA IS NULL)
    BEGIN
        SELECT CAST(0 AS BIT) AS ok, N'Verifique los campos obligatorios y sus tipos: Segmento, Línea, Rango plazo inferior (entero), Rango monto inferior (entero), Rango score inferior (entero), Subrogación (Sí o No), Estado garantía y CoR Score EA (número o porcentaje).' AS message,
               CAST(NULL AS INT) AS insertados, CAST(NULL AS INT) AS actualizados, CAST(NULL AS INT) AS afectados;
        RETURN;
    END;

    -- 5. Rangos
    IF EXISTS (SELECT 1 FROM #src WHERE NUM_RANGO_PLAZO_INFERIOR < 0 OR NUM_RANGO_PLAZO_INFERIOR > 1000)
    BEGIN
        SELECT CAST(0 AS BIT) AS ok, N'El campo Rango plazo inferior debe estar entre 0 y 1000.' AS message,
               CAST(NULL AS INT) AS insertados, CAST(NULL AS INT) AS actualizados, CAST(NULL AS INT) AS afectados;
        RETURN;
    END;
    IF EXISTS (SELECT 1 FROM #src WHERE NUM_RANGO_MONTO_INFERIOR < 0)
    BEGIN
        SELECT CAST(0 AS BIT) AS ok, N'El campo Rango monto inferior debe ser mayor o igual a 0.' AS message,
               CAST(NULL AS INT) AS insertados, CAST(NULL AS INT) AS actualizados, CAST(NULL AS INT) AS afectados;
        RETURN;
    END;
    IF EXISTS (SELECT 1 FROM #src WHERE NUM_RANGO_SCORE_INFERIOR < 0 OR NUM_RANGO_SCORE_INFERIOR > 1000)
    BEGIN
        SELECT CAST(0 AS BIT) AS ok, N'El campo Rango score inferior debe estar entre 0 y 1000.' AS message,
               CAST(NULL AS INT) AS insertados, CAST(NULL AS INT) AS actualizados, CAST(NULL AS INT) AS afectados;
        RETURN;
    END;
    IF EXISTS (SELECT 1 FROM #src WHERE NUM_COSTO_RIESGO_EA < 0 OR NUM_COSTO_RIESGO_EA > 1)
    BEGIN
        SELECT CAST(0 AS BIT) AS ok, N'El campo CoR Score EA debe estar entre 0% y 100%.' AS message,
               CAST(NULL AS INT) AS insertados, CAST(NULL AS INT) AS actualizados, CAST(NULL AS INT) AS afectados;
        RETURN;
    END;

    -- 6. Mapeo a catalogos (#src_mapped): descripcion -> ID con INNER JOIN comparando UPPER(LTRIM(RTRIM(...))).
    --    Se guarda la descripcion canonica del catalogo (la que se muestra en los mensajes).
    SELECT s.NUM_FILA,
           c0.NUM_ID_SEGMENTO AS NUM_ID_SEGMENTO,
           c0.STR_NOMBRE AS STR_SEGMENTO,
           c1.NUM_ID_LINEA AS NUM_ID_PRODUCTOS_TIPO_CREDITO,
           c1.STR_NOMBRE AS STR_LINEA,
           s.NUM_RANGO_PLAZO_INFERIOR,
           s.NUM_RANGO_MONTO_INFERIOR,
           s.NUM_RANGO_SCORE_INFERIOR,
           s.BLN_SUBROGACION,
           c6.NUM_ID_ESTADO_GARANTIA AS NUM_ID_ESTADO_GARANTIA,
           c6.STR_DESCRIPCION AS STR_ESTADO_GARANTIA,
           s.NUM_COSTO_RIESGO_EA,
           s.STR_USUARIO,
           s.DTM_FECHA
    INTO #src_mapped
    FROM #src s
    JOIN ADMMPP.TBL_SEGMENTOS c0 ON UPPER(LTRIM(RTRIM(c0.STR_NOMBRE))) = UPPER(LTRIM(RTRIM(s.STR_SEGMENTO))) AND c0.BLN_ACTIVO = 1
    JOIN ADMMPP.TBL_VIV_LINEAS_CREDITO c1 ON UPPER(LTRIM(RTRIM(c1.STR_NOMBRE))) = UPPER(LTRIM(RTRIM(s.STR_LINEA))) AND c1.BLN_ACTIVO = 1
    JOIN ADMMPP.TBL_VIV_ESTADOS_GARANTIAS c6 ON UPPER(LTRIM(RTRIM(c6.STR_DESCRIPCION))) = UPPER(LTRIM(RTRIM(s.STR_ESTADO_GARANTIA)));

    -- 7. Catalogos principales no encontrados (lista con STRING_AGG)
    SET @msg = (SELECT STRING_AGG(x.STR_SEGMENTO, N', ') FROM (SELECT DISTINCT s.STR_SEGMENTO FROM #src s
                WHERE NOT EXISTS (SELECT 1 FROM ADMMPP.TBL_SEGMENTOS c WHERE UPPER(LTRIM(RTRIM(c.STR_NOMBRE))) = UPPER(LTRIM(RTRIM(s.STR_SEGMENTO))) AND c.BLN_ACTIVO = 1)) x);
    IF @msg IS NOT NULL
    BEGIN
        SELECT CAST(0 AS BIT) AS ok, CONCAT(N'Los siguientes segmentos no se encuentran parametrizados: ', @msg) AS message,
               CAST(NULL AS INT) AS insertados, CAST(NULL AS INT) AS actualizados, CAST(NULL AS INT) AS afectados;
        RETURN;
    END;
    SET @msg = (SELECT STRING_AGG(x.STR_LINEA, N', ') FROM (SELECT DISTINCT s.STR_LINEA FROM #src s
                WHERE NOT EXISTS (SELECT 1 FROM ADMMPP.TBL_VIV_LINEAS_CREDITO c WHERE UPPER(LTRIM(RTRIM(c.STR_NOMBRE))) = UPPER(LTRIM(RTRIM(s.STR_LINEA))) AND c.BLN_ACTIVO = 1)) x);
    IF @msg IS NOT NULL
    BEGIN
        SELECT CAST(0 AS BIT) AS ok, CONCAT(N'Las siguientes líneas de crédito no se encuentran parametrizadas: ', @msg) AS message,
               CAST(NULL AS INT) AS insertados, CAST(NULL AS INT) AS actualizados, CAST(NULL AS INT) AS afectados;
        RETURN;
    END;
    -- 8. Demas catalogos no encontrados
    SET @msg = (SELECT STRING_AGG(x.STR_ESTADO_GARANTIA, N', ') FROM (SELECT DISTINCT s.STR_ESTADO_GARANTIA FROM #src s
                WHERE NOT EXISTS (SELECT 1 FROM ADMMPP.TBL_VIV_ESTADOS_GARANTIAS c WHERE UPPER(LTRIM(RTRIM(c.STR_DESCRIPCION))) = UPPER(LTRIM(RTRIM(s.STR_ESTADO_GARANTIA))))) x);
    IF @msg IS NOT NULL
    BEGIN
        SELECT CAST(0 AS BIT) AS ok, CONCAT(N'Los siguientes estados de garantía no se encuentran parametrizados: ', @msg) AS message,
               CAST(NULL AS INT) AS insertados, CAST(NULL AS INT) AS actualizados, CAST(NULL AS INT) AS afectados;
        RETURN;
    END;
    -- 10. Duplicados dentro del archivo (GROUP BY sobre la llave funcional con HAVING COUNT(*) > 1). Mensaje: S0 v2: llave completa en el orden de la HU, catalogos por descripcion, booleanos Sí/No, CONCAT sobre el primer duplicado.
    SELECT TOP (1) @msg = CONCAT(N'El registro que intenta cargar ya existe para la llave ', N'Segmento=', m.STR_SEGMENTO, N', ', N'Línea=', m.STR_LINEA, N', ', N'Plazo=', m.NUM_RANGO_PLAZO_INFERIOR, N', ', N'Monto=', m.NUM_RANGO_MONTO_INFERIOR, N', ', N'Score=', m.NUM_RANGO_SCORE_INFERIOR, N', ', N'Subrogación=', IIF(m.BLN_SUBROGACION = 1, N'Sí', N'No'), N', ', N'Estado=', m.STR_ESTADO_GARANTIA)
    FROM #src_mapped m
    GROUP BY m.NUM_ID_SEGMENTO, m.STR_SEGMENTO, m.NUM_ID_PRODUCTOS_TIPO_CREDITO, m.STR_LINEA, m.NUM_RANGO_PLAZO_INFERIOR, m.NUM_RANGO_MONTO_INFERIOR, m.NUM_RANGO_SCORE_INFERIOR, m.BLN_SUBROGACION, m.NUM_ID_ESTADO_GARANTIA, m.STR_ESTADO_GARANTIA
    HAVING COUNT(*) > 1
    ORDER BY m.STR_SEGMENTO, m.STR_LINEA, m.NUM_RANGO_PLAZO_INFERIOR, m.NUM_RANGO_MONTO_INFERIOR, m.NUM_RANGO_SCORE_INFERIOR, m.BLN_SUBROGACION, m.STR_ESTADO_GARANTIA;
    IF @msg IS NOT NULL
    BEGIN
        SELECT CAST(0 AS BIT) AS ok, @msg AS message,
               CAST(NULL AS INT) AS insertados, CAST(NULL AS INT) AS actualizados, CAST(NULL AS INT) AS afectados;
        RETURN;
    END;
    -- 11. Duplicados contra la tabla: solo si @truncate = 0 (mismo mensaje S0 v2)
    IF ISNULL(@truncate, 0) = 0
    BEGIN
        SELECT TOP (1) @msg = CONCAT(N'El registro que intenta cargar ya existe para la llave ', N'Segmento=', m.STR_SEGMENTO, N', ', N'Línea=', m.STR_LINEA, N', ', N'Plazo=', m.NUM_RANGO_PLAZO_INFERIOR, N', ', N'Monto=', m.NUM_RANGO_MONTO_INFERIOR, N', ', N'Score=', m.NUM_RANGO_SCORE_INFERIOR, N', ', N'Subrogación=', IIF(m.BLN_SUBROGACION = 1, N'Sí', N'No'), N', ', N'Estado=', m.STR_ESTADO_GARANTIA)
        FROM #src_mapped m
        JOIN ADMMPP.TBL_VIV_COSTO_RIESGO t ON t.NUM_ID_SEGMENTO = m.NUM_ID_SEGMENTO AND t.NUM_ID_PRODUCTOS_TIPO_CREDITO = m.NUM_ID_PRODUCTOS_TIPO_CREDITO AND t.NUM_RANGO_PLAZO_INFERIOR = m.NUM_RANGO_PLAZO_INFERIOR AND t.NUM_RANGO_MONTO_INFERIOR = m.NUM_RANGO_MONTO_INFERIOR AND t.NUM_RANGO_SCORE_INFERIOR = m.NUM_RANGO_SCORE_INFERIOR AND t.BLN_SUBROGACION = m.BLN_SUBROGACION AND t.NUM_ID_ESTADO_GARANTIA = m.NUM_ID_ESTADO_GARANTIA
        ORDER BY m.STR_SEGMENTO, m.STR_LINEA, m.NUM_RANGO_PLAZO_INFERIOR, m.NUM_RANGO_MONTO_INFERIOR, m.NUM_RANGO_SCORE_INFERIOR, m.BLN_SUBROGACION, m.STR_ESTADO_GARANTIA;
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
        IF @truncate = 1 TRUNCATE TABLE ADMMPP.TBL_VIV_COSTO_RIESGO;   -- solo despues de pasar todas las validaciones

        -- 13. Insertar (NOT EXISTS sobre la misma llave)
        INSERT INTO ADMMPP.TBL_VIV_COSTO_RIESGO
            (NUM_ID_SEGMENTO, NUM_ID_PRODUCTOS_TIPO_CREDITO, NUM_RANGO_PLAZO_INFERIOR, NUM_RANGO_MONTO_INFERIOR, NUM_RANGO_SCORE_INFERIOR, BLN_SUBROGACION, NUM_ID_ESTADO_GARANTIA, NUM_COSTO_RIESGO_EA, STR_USUARIO_CREACION, DTM_FECHA_CREACION)
        SELECT m.NUM_ID_SEGMENTO, m.NUM_ID_PRODUCTOS_TIPO_CREDITO, m.NUM_RANGO_PLAZO_INFERIOR, m.NUM_RANGO_MONTO_INFERIOR, m.NUM_RANGO_SCORE_INFERIOR, m.BLN_SUBROGACION, m.NUM_ID_ESTADO_GARANTIA, CAST(m.NUM_COSTO_RIESGO_EA AS DECIMAL(9,6)), m.STR_USUARIO, m.DTM_FECHA
        FROM #src_mapped m
        WHERE NOT EXISTS (SELECT 1 FROM ADMMPP.TBL_VIV_COSTO_RIESGO t WHERE t.NUM_ID_SEGMENTO = m.NUM_ID_SEGMENTO AND t.NUM_ID_PRODUCTOS_TIPO_CREDITO = m.NUM_ID_PRODUCTOS_TIPO_CREDITO AND t.NUM_RANGO_PLAZO_INFERIOR = m.NUM_RANGO_PLAZO_INFERIOR AND t.NUM_RANGO_MONTO_INFERIOR = m.NUM_RANGO_MONTO_INFERIOR AND t.NUM_RANGO_SCORE_INFERIOR = m.NUM_RANGO_SCORE_INFERIOR AND t.BLN_SUBROGACION = m.BLN_SUBROGACION AND t.NUM_ID_ESTADO_GARANTIA = m.NUM_ID_ESTADO_GARANTIA);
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
