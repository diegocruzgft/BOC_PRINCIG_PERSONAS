-- Cargue masivo de RP Actual Vivienda (HU-VIV_020). Sigue el patron de SP_MERGE_VIV_FACTOR_AJUSTE_FTP (BD real MPP): contrato,
-- los 14 pasos en orden y mensaje de duplicado S0 v2. Se sigue SOLO el patron documentado; el script del banco no se copia.
-- SQL escrito y NO ejecutado (no hay SQL Server en el entorno de construccion).
-- Nombre: SP_MERGE_VIV_<PARAM> da 34 caracteres; se quitan vocales de derecha a izquierda
-- (TASAS_RENTAB_POND_ACT -> TASAS_RNTB_PND_CT) para caber en 30 (estandar MPP).
--  * @items_json: arreglo JSON con propiedades PascalCase: Segmento, Linea, RangoInferiorRpActual, Cluster, RangoCluster,
--    PisoRpActual, TechoRpActual, PondPortafolioActual, PondPortafolioNuevo, UserName, ProcessedDate.
--  * @truncate = 1 -> reemplazo total (lo usa el cargue de la HU, S020-1); 0 -> solo inserta lo que no existe.
--  * Salida SIEMPRE una fila: ok, message, insertados, actualizados, afectados. Error: ok = 0, message y contadores NULL.
--    Exito: ok = 1, message NULL. Las validaciones no lanzan errores: SELECT + RETURN.
--  * Auditoria: la hace el repositorio (app-side) con ok/message; este SP no audita.
--  * Porcentajes (los 5 campos numericos): se quita %, la coma pasa a punto y se divide entre 100 (quedan como fraccion;
--    12,5 % = 0.125). Rangos de la HU (S020-5 y tabla de campos) y maximo 4 decimales en porcentaje: paso 5.
--  * Reglas por confirmar que NO cubre este SP y viven en el caso de uso (conmutables): escala S020-2, ponderacion
--    actual + nueva = 100 (S020-3) y Piso <= Techo (S020-6).
--  * Catalogos: TBL_SEGMENTOS, TBL_VIV_LINEAS_CREDITO, TBL_CLUSTERS y TBL_RANGOS_CLUSTER son catalogos del sandbox
--    (sin DDL real conocido; 01_tablas_apoyo.sql y 20_tablas_apoyo_cluster.sql). La Linea se guarda en NUM_ID_PRODUCTOS_TIPO_CREDITO.
--  * Paso 9 (plazo por producto) NO aplica: esta HU no tiene producto ni plazo.
CREATE OR ALTER PROCEDURE ADMMPP_PR.SP_MERGE_VIV_TASAS_RNTB_PND_CT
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

    -- 2. Staging #src (prefijo de tipo; JSON en PascalCase)
    CREATE TABLE #src (
        NUM_FILA          INT IDENTITY(1,1) NOT NULL,
        STR_SEGMENTO      NVARCHAR(100)  NULL,
        STR_LINEA         NVARCHAR(100)  NULL,
        NUM_RANGO_INFERIOR DECIMAL(26,14) NULL,   -- fraccion
        STR_CLUSTER       NVARCHAR(100)  NULL,
        STR_RANGO_CLUSTER NVARCHAR(100)  NULL,
        NUM_PISO          DECIMAL(26,14) NULL,    -- fraccion
        NUM_TECHO         DECIMAL(26,14) NULL,    -- fraccion
        NUM_POND_ACTUAL   DECIMAL(26,14) NULL,    -- fraccion
        NUM_POND_NUEVO    DECIMAL(26,14) NULL,    -- fraccion
        STR_USUARIO       NVARCHAR(100)  NOT NULL,
        DTM_FECHA         DATETIME2(3)   NOT NULL
    );
    INSERT INTO #src (STR_SEGMENTO, STR_LINEA, NUM_RANGO_INFERIOR, STR_CLUSTER, STR_RANGO_CLUSTER, NUM_PISO, NUM_TECHO,
                      NUM_POND_ACTUAL, NUM_POND_NUEVO, STR_USUARIO, DTM_FECHA)
    SELECT NULLIF(LTRIM(RTRIM(j.Segmento)), ''),
           NULLIF(LTRIM(RTRIM(j.Linea)), ''),
           CAST(TRY_CONVERT(DECIMAL(24,12), NULLIF(LTRIM(RTRIM(REPLACE(REPLACE(j.RangoInferiorRpActual, '%', ''), ',', '.'))), '')) / 100.0 AS DECIMAL(26,14)),
           NULLIF(LTRIM(RTRIM(j.Cluster)), ''),
           NULLIF(LTRIM(RTRIM(j.RangoCluster)), ''),
           CAST(TRY_CONVERT(DECIMAL(24,12), NULLIF(LTRIM(RTRIM(REPLACE(REPLACE(j.PisoRpActual, '%', ''), ',', '.'))), '')) / 100.0 AS DECIMAL(26,14)),
           CAST(TRY_CONVERT(DECIMAL(24,12), NULLIF(LTRIM(RTRIM(REPLACE(REPLACE(j.TechoRpActual, '%', ''), ',', '.'))), '')) / 100.0 AS DECIMAL(26,14)),
           CAST(TRY_CONVERT(DECIMAL(24,12), NULLIF(LTRIM(RTRIM(REPLACE(REPLACE(j.PondPortafolioActual, '%', ''), ',', '.'))), '')) / 100.0 AS DECIMAL(26,14)),
           CAST(TRY_CONVERT(DECIMAL(24,12), NULLIF(LTRIM(RTRIM(REPLACE(REPLACE(j.PondPortafolioNuevo, '%', ''), ',', '.'))), '')) / 100.0 AS DECIMAL(26,14)),
           COALESCE(NULLIF(LTRIM(RTRIM(j.UserName)), ''), SUSER_SNAME()),
           COALESCE(TRY_CONVERT(DATETIME2(3), j.ProcessedDate), SYSDATETIME())
    FROM OPENJSON(@items_json) WITH (
        Segmento              NVARCHAR(100) '$.Segmento',
        Linea                 NVARCHAR(100) '$.Linea',
        RangoInferiorRpActual NVARCHAR(50)  '$.RangoInferiorRpActual',
        Cluster               NVARCHAR(100) '$.Cluster',
        RangoCluster          NVARCHAR(100) '$.RangoCluster',
        PisoRpActual          NVARCHAR(50)  '$.PisoRpActual',
        TechoRpActual         NVARCHAR(50)  '$.TechoRpActual',
        PondPortafolioActual  NVARCHAR(50)  '$.PondPortafolioActual',
        PondPortafolioNuevo   NVARCHAR(50)  '$.PondPortafolioNuevo',
        UserName              NVARCHAR(100) '$.UserName',
        ProcessedDate         NVARCHAR(40)  '$.ProcessedDate'
    ) j;

    -- 3. Archivo sin registros
    IF NOT EXISTS (SELECT 1 FROM #src)
    BEGIN
        SELECT CAST(0 AS BIT) AS ok, N'No se encontraron registros para procesar.' AS message,
               CAST(NULL AS INT) AS insertados, CAST(NULL AS INT) AS actualizados, CAST(NULL AS INT) AS afectados;
        RETURN;
    END;

    -- 4. Obligatorios y tipos
    IF EXISTS (SELECT 1 FROM #src WHERE STR_SEGMENTO IS NULL OR STR_LINEA IS NULL OR NUM_RANGO_INFERIOR IS NULL
                  OR STR_CLUSTER IS NULL OR STR_RANGO_CLUSTER IS NULL OR NUM_PISO IS NULL OR NUM_TECHO IS NULL
                  OR NUM_POND_ACTUAL IS NULL OR NUM_POND_NUEVO IS NULL)
    BEGIN
        SELECT CAST(0 AS BIT) AS ok, N'Verifique los campos obligatorios y sus tipos: Segmento, Línea, Rango inferior RP actual, Clúster, Rango clúster, Piso RP actual, Techo RP actual y los parámetros de ponderación del portafolio actual y nuevo (números o porcentajes).' AS message,
               CAST(NULL AS INT) AS insertados, CAST(NULL AS INT) AS actualizados, CAST(NULL AS INT) AS afectados;
        RETURN;
    END;

    -- 5. Rangos (fraccion): rango inferior -9999999999 % a 100 %; piso -100 % a 100 %; techo y ponderaciones 0 % a 100 %;
    --    maximo 4 decimales en porcentaje (6 en fraccion)
    IF EXISTS (SELECT 1 FROM #src WHERE NUM_RANGO_INFERIOR < -99999999.99 OR NUM_RANGO_INFERIOR > 1)
    BEGIN
        SELECT CAST(0 AS BIT) AS ok, N'El rango inferior de RP actual debe estar entre -9999999999% y 100%.' AS message,
               CAST(NULL AS INT) AS insertados, CAST(NULL AS INT) AS actualizados, CAST(NULL AS INT) AS afectados;
        RETURN;
    END;
    IF EXISTS (SELECT 1 FROM #src WHERE NUM_PISO < -1 OR NUM_PISO > 1)
    BEGIN
        SELECT CAST(0 AS BIT) AS ok, N'El piso de RP actual debe estar entre -100% y 100%.' AS message,
               CAST(NULL AS INT) AS insertados, CAST(NULL AS INT) AS actualizados, CAST(NULL AS INT) AS afectados;
        RETURN;
    END;
    IF EXISTS (SELECT 1 FROM #src WHERE NUM_TECHO < 0 OR NUM_TECHO > 1)
    BEGIN
        SELECT CAST(0 AS BIT) AS ok, N'El techo de RP actual debe estar entre 0% y 100%.' AS message,
               CAST(NULL AS INT) AS insertados, CAST(NULL AS INT) AS actualizados, CAST(NULL AS INT) AS afectados;
        RETURN;
    END;
    IF EXISTS (SELECT 1 FROM #src WHERE NUM_POND_ACTUAL < 0 OR NUM_POND_ACTUAL > 1 OR NUM_POND_NUEVO < 0 OR NUM_POND_NUEVO > 1)
    BEGIN
        SELECT CAST(0 AS BIT) AS ok, N'Los parámetros de ponderación del portafolio deben estar entre 0% y 100%.' AS message,
               CAST(NULL AS INT) AS insertados, CAST(NULL AS INT) AS actualizados, CAST(NULL AS INT) AS afectados;
        RETURN;
    END;
    IF EXISTS (SELECT 1 FROM #src WHERE ROUND(NUM_RANGO_INFERIOR, 6) <> NUM_RANGO_INFERIOR OR ROUND(NUM_PISO, 6) <> NUM_PISO
                  OR ROUND(NUM_TECHO, 6) <> NUM_TECHO OR ROUND(NUM_POND_ACTUAL, 6) <> NUM_POND_ACTUAL OR ROUND(NUM_POND_NUEVO, 6) <> NUM_POND_NUEVO)
    BEGIN
        SELECT CAST(0 AS BIT) AS ok, N'Los valores porcentuales admiten máximo 4 decimales.' AS message,
               CAST(NULL AS INT) AS insertados, CAST(NULL AS INT) AS actualizados, CAST(NULL AS INT) AS afectados;
        RETURN;
    END;

    -- 6. Mapeo a catalogos (#src_mapped): descripcion -> ID con INNER JOIN y UPPER(LTRIM(RTRIM(...))).
    --    Se guarda la descripcion canonica del catalogo (se usa en los mensajes).
    SELECT s.NUM_FILA, g.NUM_ID_SEGMENTO, g.STR_NOMBRE AS STR_SEGMENTO,
           l.NUM_ID_LINEA AS NUM_ID_PRODUCTOS_TIPO_CREDITO, l.STR_NOMBRE AS STR_LINEA,
           s.NUM_RANGO_INFERIOR, c.NUM_ID_CLUSTER, c.STR_NOMBRE AS STR_CLUSTER,
           r.NUM_ID_RANGO_CLUSTER, r.STR_NOMBRE AS STR_RANGO_CLUSTER,
           s.NUM_PISO, s.NUM_TECHO, s.NUM_POND_ACTUAL, s.NUM_POND_NUEVO, s.STR_USUARIO, s.DTM_FECHA
    INTO #src_mapped
    FROM #src s
    JOIN ADMMPP.TBL_SEGMENTOS g          ON UPPER(LTRIM(RTRIM(g.STR_NOMBRE))) = UPPER(LTRIM(RTRIM(s.STR_SEGMENTO))) AND g.BLN_ACTIVO = 1
    JOIN ADMMPP.TBL_VIV_LINEAS_CREDITO l ON UPPER(LTRIM(RTRIM(l.STR_NOMBRE))) = UPPER(LTRIM(RTRIM(s.STR_LINEA))) AND l.BLN_ACTIVO = 1
    JOIN ADMMPP.TBL_CLUSTERS c           ON UPPER(LTRIM(RTRIM(c.STR_NOMBRE))) = UPPER(LTRIM(RTRIM(s.STR_CLUSTER))) AND c.BLN_ACTIVO = 1
    JOIN ADMMPP.TBL_RANGOS_CLUSTER r     ON UPPER(LTRIM(RTRIM(r.STR_NOMBRE))) = UPPER(LTRIM(RTRIM(s.STR_RANGO_CLUSTER))) AND r.BLN_ACTIVO = 1;

    -- 7. Segmentos y lineas de credito no encontrados (lista con STRING_AGG)
    SET @msg = (SELECT STRING_AGG(x.STR_SEGMENTO, N', ') FROM (SELECT DISTINCT s.STR_SEGMENTO FROM #src s
                WHERE NOT EXISTS (SELECT 1 FROM ADMMPP.TBL_SEGMENTOS g WHERE UPPER(LTRIM(RTRIM(g.STR_NOMBRE))) = UPPER(LTRIM(RTRIM(s.STR_SEGMENTO))) AND g.BLN_ACTIVO = 1)) x);
    IF @msg IS NOT NULL
    BEGIN
        SELECT CAST(0 AS BIT) AS ok, CONCAT(N'Los siguientes segmentos no se encuentran parametrizados: ', @msg) AS message,
               CAST(NULL AS INT) AS insertados, CAST(NULL AS INT) AS actualizados, CAST(NULL AS INT) AS afectados;
        RETURN;
    END;
    SET @msg = (SELECT STRING_AGG(x.STR_LINEA, N', ') FROM (SELECT DISTINCT s.STR_LINEA FROM #src s
                WHERE NOT EXISTS (SELECT 1 FROM ADMMPP.TBL_VIV_LINEAS_CREDITO l WHERE UPPER(LTRIM(RTRIM(l.STR_NOMBRE))) = UPPER(LTRIM(RTRIM(s.STR_LINEA))) AND l.BLN_ACTIVO = 1)) x);
    IF @msg IS NOT NULL
    BEGIN
        SELECT CAST(0 AS BIT) AS ok, CONCAT(N'Las siguientes líneas de crédito no se encuentran parametrizadas: ', @msg) AS message,
               CAST(NULL AS INT) AS insertados, CAST(NULL AS INT) AS actualizados, CAST(NULL AS INT) AS afectados;
        RETURN;
    END;

    -- 8. Clusters y rangos de cluster no encontrados
    SET @msg = (SELECT STRING_AGG(x.STR_CLUSTER, N', ') FROM (SELECT DISTINCT s.STR_CLUSTER FROM #src s
                WHERE NOT EXISTS (SELECT 1 FROM ADMMPP.TBL_CLUSTERS c WHERE UPPER(LTRIM(RTRIM(c.STR_NOMBRE))) = UPPER(LTRIM(RTRIM(s.STR_CLUSTER))) AND c.BLN_ACTIVO = 1)) x);
    IF @msg IS NOT NULL
    BEGIN
        SELECT CAST(0 AS BIT) AS ok, CONCAT(N'Los siguientes clústeres no se encuentran parametrizados: ', @msg) AS message,
               CAST(NULL AS INT) AS insertados, CAST(NULL AS INT) AS actualizados, CAST(NULL AS INT) AS afectados;
        RETURN;
    END;
    SET @msg = (SELECT STRING_AGG(x.STR_RANGO_CLUSTER, N', ') FROM (SELECT DISTINCT s.STR_RANGO_CLUSTER FROM #src s
                WHERE NOT EXISTS (SELECT 1 FROM ADMMPP.TBL_RANGOS_CLUSTER r WHERE UPPER(LTRIM(RTRIM(r.STR_NOMBRE))) = UPPER(LTRIM(RTRIM(s.STR_RANGO_CLUSTER))) AND r.BLN_ACTIVO = 1)) x);
    IF @msg IS NOT NULL
    BEGIN
        SELECT CAST(0 AS BIT) AS ok, CONCAT(N'Los siguientes rangos de clúster no se encuentran parametrizados: ', @msg) AS message,
               CAST(NULL AS INT) AS insertados, CAST(NULL AS INT) AS actualizados, CAST(NULL AS INT) AS afectados;
        RETURN;
    END;

    -- 9. Plazo por producto: NO aplica (la HU no tiene producto ni plazo).

    -- 10. Duplicados dentro del archivo. Mensaje S0 v2: llave completa en el orden de la HU, catalogos por descripcion,
    --     armado con CONCAT sobre el primer duplicado.
    SELECT TOP (1) @msg = CONCAT(N'El registro que intenta cargar ya existe para la llave Segmento=', STR_SEGMENTO,
                                 N', Línea=', STR_LINEA, N', Rango inferior RP actual=', FORMAT(NUM_RANGO_INFERIOR * 100, N'0.####', N'en-US'),
                                 N', Clúster=', STR_CLUSTER, N', Rango clúster=', STR_RANGO_CLUSTER)
    FROM #src_mapped
    GROUP BY NUM_ID_SEGMENTO, STR_SEGMENTO, NUM_ID_PRODUCTOS_TIPO_CREDITO, STR_LINEA, NUM_RANGO_INFERIOR,
             NUM_ID_CLUSTER, STR_CLUSTER, NUM_ID_RANGO_CLUSTER, STR_RANGO_CLUSTER
    HAVING COUNT(*) > 1
    ORDER BY STR_SEGMENTO, STR_LINEA, NUM_RANGO_INFERIOR, STR_CLUSTER, STR_RANGO_CLUSTER;
    IF @msg IS NOT NULL
    BEGIN
        SELECT CAST(0 AS BIT) AS ok, @msg AS message,
               CAST(NULL AS INT) AS insertados, CAST(NULL AS INT) AS actualizados, CAST(NULL AS INT) AS afectados;
        RETURN;
    END;

    -- 11. Duplicados contra la tabla: solo si @truncate = 0 (mismo mensaje)
    IF ISNULL(@truncate, 0) = 0
    BEGIN
        SELECT TOP (1) @msg = CONCAT(N'El registro que intenta cargar ya existe para la llave Segmento=', m.STR_SEGMENTO,
                                     N', Línea=', m.STR_LINEA, N', Rango inferior RP actual=', FORMAT(m.NUM_RANGO_INFERIOR * 100, N'0.####', N'en-US'),
                                     N', Clúster=', m.STR_CLUSTER, N', Rango clúster=', m.STR_RANGO_CLUSTER)
        FROM #src_mapped m
        JOIN ADMMPP.TBL_VIV_TASAS_RENTAB_POND_ACT t
          ON t.NUM_ID_SEGMENTO = m.NUM_ID_SEGMENTO AND t.NUM_ID_PRODUCTOS_TIPO_CREDITO = m.NUM_ID_PRODUCTOS_TIPO_CREDITO
         AND t.NUM_RANGO_INFERIOR_RP_ACTUAL = CAST(m.NUM_RANGO_INFERIOR AS DECIMAL(16,6))
         AND t.NUM_ID_CLUSTER = m.NUM_ID_CLUSTER AND t.NUM_ID_RANGO_CLUSTER = m.NUM_ID_RANGO_CLUSTER
        ORDER BY m.STR_SEGMENTO, m.STR_LINEA, m.NUM_RANGO_INFERIOR, m.STR_CLUSTER, m.STR_RANGO_CLUSTER;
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
        IF @truncate = 1 TRUNCATE TABLE ADMMPP.TBL_VIV_TASAS_RENTAB_POND_ACT;   -- solo despues de pasar todas las validaciones

        -- 13. Insertar (NOT EXISTS sobre la misma llave)
        INSERT INTO ADMMPP.TBL_VIV_TASAS_RENTAB_POND_ACT
            (NUM_ID_SEGMENTO, NUM_ID_PRODUCTOS_TIPO_CREDITO, NUM_RANGO_INFERIOR_RP_ACTUAL, NUM_ID_CLUSTER, NUM_ID_RANGO_CLUSTER,
             NUM_PISO_RP_ACTUAL, NUM_TECHO_RP_ACTUAL, NUM_POND_PORTAFOLIO_ACTUAL, NUM_POND_PORTAFOLIO_NUEVO,
             STR_USUARIO_CREACION, DTM_FECHA_CREACION)
        SELECT m.NUM_ID_SEGMENTO, m.NUM_ID_PRODUCTOS_TIPO_CREDITO, CAST(m.NUM_RANGO_INFERIOR AS DECIMAL(16,6)), m.NUM_ID_CLUSTER,
               m.NUM_ID_RANGO_CLUSTER, CAST(m.NUM_PISO AS DECIMAL(9,6)), CAST(m.NUM_TECHO AS DECIMAL(9,6)),
               CAST(m.NUM_POND_ACTUAL AS DECIMAL(9,6)), CAST(m.NUM_POND_NUEVO AS DECIMAL(9,6)), m.STR_USUARIO, m.DTM_FECHA
        FROM #src_mapped m
        WHERE NOT EXISTS (SELECT 1 FROM ADMMPP.TBL_VIV_TASAS_RENTAB_POND_ACT t
                          WHERE t.NUM_ID_SEGMENTO = m.NUM_ID_SEGMENTO AND t.NUM_ID_PRODUCTOS_TIPO_CREDITO = m.NUM_ID_PRODUCTOS_TIPO_CREDITO
                            AND t.NUM_RANGO_INFERIOR_RP_ACTUAL = CAST(m.NUM_RANGO_INFERIOR AS DECIMAL(16,6))
                            AND t.NUM_ID_CLUSTER = m.NUM_ID_CLUSTER AND t.NUM_ID_RANGO_CLUSTER = m.NUM_ID_RANGO_CLUSTER);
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
