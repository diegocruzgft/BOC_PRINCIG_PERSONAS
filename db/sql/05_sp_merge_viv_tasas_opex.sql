-- Cargue masivo de OPEX Vivienda (HU-VIV_018). Sigue el patron de SP_MERGE_VIV_FACTOR_AJUSTE_FTP (BD real MPP): contrato,
-- los 14 pasos en orden y mensaje de duplicado S0 v2. Se sigue SOLO el patron documentado; el script del banco no se copia.
-- SQL escrito y NO ejecutado (no hay SQL Server en el entorno de construccion).
--  * @items_json: arreglo JSON con propiedades PascalCase: Segmento, Linea, RangoPlazoInferior, RangoMontoInferior,
--    OpexEa, UserName, ProcessedDate (las que envia VivOpex.to_dict()). Producto es OPCIONAL: el Excel de la HU no trae
--    producto, asi que si falta se usa el producto de Vivienda (ADMMPP.TBL_PRODUCTOS, NUM_ID_PRODUCTO = 3) y el plazo se
--    valida contra ese producto (paso 9). Plazo y monto pueden llegar como numero JSON con decimales (60.0): se aceptan si son enteros.
--  * @truncate = 1 -> reemplazo total (lo usa el cargue de la HU); 0 -> solo inserta lo que no existe.
--  * Salida SIEMPRE una fila: ok, message, insertados, actualizados, afectados. Error: ok = 0, message y contadores NULL.
--    Exito: ok = 1, message NULL. Las validaciones no lanzan errores: SELECT + RETURN.
--  * Auditoria: la hace el repositorio (app-side) con ok/message; este SP no audita.
--  * Catalogos: TBL_PRODUCTOS y TBL_PRODUCTO_PLAZOS son reales (replica en sandbox, 01_tablas_apoyo.sql);
--    TBL_SEGMENTOS y TBL_VIV_LINEAS_CREDITO son catalogos del sandbox (sin DDL real conocido).
--  * OpexEa: se quita %, la coma pasa a punto y se divide entre 100 (queda como fraccion; 12,5 % = 0.125).
CREATE OR ALTER PROCEDURE ADMMPP_PR.SP_MERGE_VIV_TASAS_OPEX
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
        NUM_FILA                 INT IDENTITY(1,1) NOT NULL,
        STR_PRODUCTO             NVARCHAR(100) NULL,
        STR_SEGMENTO             NVARCHAR(100) NULL,
        STR_LINEA                NVARCHAR(100) NULL,
        NUM_RANGO_PLAZO_INFERIOR INT           NULL,
        NUM_RANGO_MONTO_INFERIOR BIGINT        NULL,
        NUM_OPEX_EA              DECIMAL(20,14) NULL,   -- fraccion
        STR_USUARIO              NVARCHAR(100) NOT NULL,
        DTM_FECHA                DATETIME2(3)  NOT NULL
    );
    INSERT INTO #src (STR_PRODUCTO, STR_SEGMENTO, STR_LINEA, NUM_RANGO_PLAZO_INFERIOR, NUM_RANGO_MONTO_INFERIOR, NUM_OPEX_EA, STR_USUARIO, DTM_FECHA)
    SELECT COALESCE(NULLIF(LTRIM(RTRIM(j.Producto)), ''), (SELECT TOP (1) STR_DESCRIPCION FROM ADMMPP.TBL_PRODUCTOS WHERE NUM_ID_PRODUCTO = 3)),
           NULLIF(LTRIM(RTRIM(j.Segmento)), ''),
           NULLIF(LTRIM(RTRIM(j.Linea)), ''),
           CASE WHEN TRY_CONVERT(DECIMAL(38,6), NULLIF(LTRIM(RTRIM(j.RangoPlazoInferior)), '')) = FLOOR(TRY_CONVERT(DECIMAL(38,6), NULLIF(LTRIM(RTRIM(j.RangoPlazoInferior)), '')))
                THEN TRY_CONVERT(INT, TRY_CONVERT(DECIMAL(38,6), NULLIF(LTRIM(RTRIM(j.RangoPlazoInferior)), ''))) END,
           CASE WHEN TRY_CONVERT(DECIMAL(38,6), NULLIF(LTRIM(RTRIM(j.RangoMontoInferior)), '')) = FLOOR(TRY_CONVERT(DECIMAL(38,6), NULLIF(LTRIM(RTRIM(j.RangoMontoInferior)), '')))
                THEN TRY_CONVERT(BIGINT, TRY_CONVERT(DECIMAL(38,6), NULLIF(LTRIM(RTRIM(j.RangoMontoInferior)), ''))) END,
           CAST(TRY_CONVERT(DECIMAL(18,12), NULLIF(LTRIM(RTRIM(REPLACE(REPLACE(j.OpexEa, '%', ''), ',', '.'))), '')) / 100.0 AS DECIMAL(20,14)),
           COALESCE(NULLIF(LTRIM(RTRIM(j.UserName)), ''), SUSER_SNAME()),
           COALESCE(TRY_CONVERT(DATETIME2(3), j.ProcessedDate), SYSDATETIME())
    FROM OPENJSON(@items_json) WITH (
        Producto           NVARCHAR(100) '$.Producto',
        Segmento           NVARCHAR(100) '$.Segmento',
        Linea              NVARCHAR(100) '$.Linea',
        RangoPlazoInferior NVARCHAR(50)  '$.RangoPlazoInferior',
        RangoMontoInferior NVARCHAR(50)  '$.RangoMontoInferior',
        OpexEa             NVARCHAR(50)  '$.OpexEa',
        UserName           NVARCHAR(100) '$.UserName',
        ProcessedDate      NVARCHAR(40)  '$.ProcessedDate'
    ) j;

    -- 3. Archivo sin registros
    IF NOT EXISTS (SELECT 1 FROM #src)
    BEGIN
        SELECT CAST(0 AS BIT) AS ok, N'No se encontraron registros para procesar.' AS message,
               CAST(NULL AS INT) AS insertados, CAST(NULL AS INT) AS actualizados, CAST(NULL AS INT) AS afectados;
        RETURN;
    END;

    -- 4. Obligatorios y tipos (el plazo debe ser > 0)
    IF EXISTS (SELECT 1 FROM #src WHERE STR_PRODUCTO IS NULL OR STR_SEGMENTO IS NULL OR STR_LINEA IS NULL
                  OR NUM_RANGO_PLAZO_INFERIOR IS NULL OR NUM_RANGO_PLAZO_INFERIOR <= 0
                  OR NUM_RANGO_MONTO_INFERIOR IS NULL OR NUM_OPEX_EA IS NULL)
    BEGIN
        SELECT CAST(0 AS BIT) AS ok,
               N'Verifique los campos obligatorios y sus tipos: Segmento, Línea, Rango plazo inferior (entero mayor a 0), Rango monto inferior (entero) y OPEX EA (número o porcentaje).' AS message,
               CAST(NULL AS INT) AS insertados, CAST(NULL AS INT) AS actualizados, CAST(NULL AS INT) AS afectados;
        RETURN;
    END;

    -- 5. Rangos: monto >= 0; OPEX entre 0 % y 100 % (fraccion 0..1) con maximo 4 decimales en porcentaje (6 en fraccion)
    IF EXISTS (SELECT 1 FROM #src WHERE NUM_RANGO_MONTO_INFERIOR < 0)
    BEGIN
        SELECT CAST(0 AS BIT) AS ok, N'El rango de monto inferior debe ser mayor o igual a 0.' AS message,
               CAST(NULL AS INT) AS insertados, CAST(NULL AS INT) AS actualizados, CAST(NULL AS INT) AS afectados;
        RETURN;
    END;
    IF EXISTS (SELECT 1 FROM #src WHERE NUM_OPEX_EA < 0 OR NUM_OPEX_EA > 1)
    BEGIN
        SELECT CAST(0 AS BIT) AS ok, N'El OPEX EA debe estar entre 0% y 100%.' AS message,
               CAST(NULL AS INT) AS insertados, CAST(NULL AS INT) AS actualizados, CAST(NULL AS INT) AS afectados;
        RETURN;
    END;
    IF EXISTS (SELECT 1 FROM #src WHERE ROUND(NUM_OPEX_EA, 6) <> NUM_OPEX_EA)
    BEGIN
        SELECT CAST(0 AS BIT) AS ok, N'El OPEX EA admite máximo 4 decimales.' AS message,
               CAST(NULL AS INT) AS insertados, CAST(NULL AS INT) AS actualizados, CAST(NULL AS INT) AS afectados;
        RETURN;
    END;

    -- 6. Mapeo a catalogos (#src_mapped): descripcion -> ID con INNER JOIN y UPPER(LTRIM(RTRIM(...))).
    --    Se guarda la descripcion canonica del catalogo (se usa en los mensajes).
    SELECT s.NUM_FILA, p.NUM_ID_PRODUCTO, p.STR_DESCRIPCION AS STR_PRODUCTO,
           g.NUM_ID_SEGMENTO, g.STR_NOMBRE AS STR_SEGMENTO,
           l.NUM_ID_LINEA AS NUM_ID_PRODUCTOS_TIPO_CREDITO, l.STR_NOMBRE AS STR_LINEA,
           s.NUM_RANGO_PLAZO_INFERIOR, s.NUM_RANGO_MONTO_INFERIOR, s.NUM_OPEX_EA, s.STR_USUARIO, s.DTM_FECHA
    INTO #src_mapped
    FROM #src s
    JOIN ADMMPP.TBL_PRODUCTOS p ON UPPER(LTRIM(RTRIM(p.STR_DESCRIPCION))) = UPPER(LTRIM(RTRIM(s.STR_PRODUCTO)))
    JOIN ADMMPP.TBL_SEGMENTOS g ON UPPER(LTRIM(RTRIM(g.STR_NOMBRE))) = UPPER(LTRIM(RTRIM(s.STR_SEGMENTO))) AND g.BLN_ACTIVO = 1
    JOIN ADMMPP.TBL_VIV_LINEAS_CREDITO l ON UPPER(LTRIM(RTRIM(l.STR_NOMBRE))) = UPPER(LTRIM(RTRIM(s.STR_LINEA))) AND l.BLN_ACTIVO = 1;

    -- 7. Productos y segmentos no encontrados (lista con STRING_AGG)
    SET @msg = (SELECT STRING_AGG(x.STR_PRODUCTO, N', ') FROM (SELECT DISTINCT s.STR_PRODUCTO FROM #src s
                WHERE NOT EXISTS (SELECT 1 FROM ADMMPP.TBL_PRODUCTOS p WHERE UPPER(LTRIM(RTRIM(p.STR_DESCRIPCION))) = UPPER(LTRIM(RTRIM(s.STR_PRODUCTO))))) x);
    IF @msg IS NOT NULL
    BEGIN
        SELECT CAST(0 AS BIT) AS ok, CONCAT(N'Los siguientes productos no se encuentran parametrizados: ', @msg) AS message,
               CAST(NULL AS INT) AS insertados, CAST(NULL AS INT) AS actualizados, CAST(NULL AS INT) AS afectados;
        RETURN;
    END;
    SET @msg = (SELECT STRING_AGG(x.STR_SEGMENTO, N', ') FROM (SELECT DISTINCT s.STR_SEGMENTO FROM #src s
                WHERE NOT EXISTS (SELECT 1 FROM ADMMPP.TBL_SEGMENTOS g WHERE UPPER(LTRIM(RTRIM(g.STR_NOMBRE))) = UPPER(LTRIM(RTRIM(s.STR_SEGMENTO))) AND g.BLN_ACTIVO = 1)) x);
    IF @msg IS NOT NULL
    BEGIN
        SELECT CAST(0 AS BIT) AS ok, CONCAT(N'Los siguientes segmentos no se encuentran parametrizados: ', @msg) AS message,
               CAST(NULL AS INT) AS insertados, CAST(NULL AS INT) AS actualizados, CAST(NULL AS INT) AS afectados;
        RETURN;
    END;

    -- 8. Lineas de credito no encontradas
    SET @msg = (SELECT STRING_AGG(x.STR_LINEA, N', ') FROM (SELECT DISTINCT s.STR_LINEA FROM #src s
                WHERE NOT EXISTS (SELECT 1 FROM ADMMPP.TBL_VIV_LINEAS_CREDITO l WHERE UPPER(LTRIM(RTRIM(l.STR_NOMBRE))) = UPPER(LTRIM(RTRIM(s.STR_LINEA))) AND l.BLN_ACTIVO = 1)) x);
    IF @msg IS NOT NULL
    BEGIN
        SELECT CAST(0 AS BIT) AS ok, CONCAT(N'Las siguientes líneas de crédito no se encuentran parametrizadas: ', @msg) AS message,
               CAST(NULL AS INT) AS insertados, CAST(NULL AS INT) AS actualizados, CAST(NULL AS INT) AS afectados;
        RETURN;
    END;

    -- 9. Plazo por producto contra TBL_PRODUCTO_PLAZOS (NUM_PLAZO concatenado con ';', separado con STRING_SPLIT)
    SET @msg = (SELECT STRING_AGG(CONCAT(x.STR_PRODUCTO, N' - plazo ', x.NUM_RANGO_PLAZO_INFERIOR), N', ')
                FROM (SELECT DISTINCT m.STR_PRODUCTO, m.NUM_RANGO_PLAZO_INFERIOR FROM #src_mapped m
                      WHERE NOT EXISTS (SELECT 1 FROM ADMMPP.TBL_PRODUCTO_PLAZOS pp
                                        CROSS APPLY STRING_SPLIT(pp.NUM_PLAZO, ';') z
                                        WHERE pp.NUM_ID_PRODUCTO = m.NUM_ID_PRODUCTO
                                          AND TRY_CONVERT(INT, LTRIM(RTRIM(z.value))) = m.NUM_RANGO_PLAZO_INFERIOR)) x);
    IF @msg IS NOT NULL
    BEGIN
        SELECT CAST(0 AS BIT) AS ok, CONCAT(N'Existen plazos que no están parametrizados para el producto: ', @msg) AS message,
               CAST(NULL AS INT) AS insertados, CAST(NULL AS INT) AS actualizados, CAST(NULL AS INT) AS afectados;
        RETURN;
    END;

    -- 10. Duplicados dentro del archivo. Mensaje S0 v2: llave completa en el orden de la HU, catalogos por descripcion,
    --     armado con CONCAT sobre el primer duplicado.
    SELECT TOP (1) @msg = CONCAT(N'El registro que intenta cargar ya existe para la llave Segmento=', STR_SEGMENTO,
                                 N', Línea=', STR_LINEA, N', Rango plazo inferior=', NUM_RANGO_PLAZO_INFERIOR,
                                 N', Rango monto inferior=', NUM_RANGO_MONTO_INFERIOR)
    FROM #src_mapped
    GROUP BY NUM_ID_SEGMENTO, STR_SEGMENTO, NUM_ID_PRODUCTOS_TIPO_CREDITO, STR_LINEA, NUM_RANGO_PLAZO_INFERIOR, NUM_RANGO_MONTO_INFERIOR
    HAVING COUNT(*) > 1
    ORDER BY STR_SEGMENTO, STR_LINEA, NUM_RANGO_PLAZO_INFERIOR, NUM_RANGO_MONTO_INFERIOR;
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
                                     N', Línea=', m.STR_LINEA, N', Rango plazo inferior=', m.NUM_RANGO_PLAZO_INFERIOR,
                                     N', Rango monto inferior=', m.NUM_RANGO_MONTO_INFERIOR)
        FROM #src_mapped m
        JOIN ADMMPP.TBL_VIV_TASAS_OPEX t
          ON t.NUM_ID_SEGMENTO = m.NUM_ID_SEGMENTO AND t.NUM_ID_PRODUCTOS_TIPO_CREDITO = m.NUM_ID_PRODUCTOS_TIPO_CREDITO
         AND t.NUM_RANGO_PLAZO_INFERIOR = m.NUM_RANGO_PLAZO_INFERIOR AND t.NUM_RANGO_MONTO_INFERIOR = m.NUM_RANGO_MONTO_INFERIOR
        ORDER BY m.STR_SEGMENTO, m.STR_LINEA, m.NUM_RANGO_PLAZO_INFERIOR, m.NUM_RANGO_MONTO_INFERIOR;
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
        IF @truncate = 1 TRUNCATE TABLE ADMMPP.TBL_VIV_TASAS_OPEX;   -- solo despues de pasar todas las validaciones

        -- 13. Insertar (NOT EXISTS sobre la misma llave)
        INSERT INTO ADMMPP.TBL_VIV_TASAS_OPEX
            (NUM_ID_SEGMENTO, NUM_ID_PRODUCTOS_TIPO_CREDITO, NUM_RANGO_PLAZO_INFERIOR, NUM_RANGO_MONTO_INFERIOR,
             NUM_OPEX_EA, STR_USUARIO_CREACION, DTM_FECHA_CREACION)
        SELECT m.NUM_ID_SEGMENTO, m.NUM_ID_PRODUCTOS_TIPO_CREDITO, m.NUM_RANGO_PLAZO_INFERIOR, m.NUM_RANGO_MONTO_INFERIOR,
               CAST(m.NUM_OPEX_EA AS DECIMAL(9,6)), m.STR_USUARIO, m.DTM_FECHA
        FROM #src_mapped m
        WHERE NOT EXISTS (SELECT 1 FROM ADMMPP.TBL_VIV_TASAS_OPEX t
                          WHERE t.NUM_ID_SEGMENTO = m.NUM_ID_SEGMENTO AND t.NUM_ID_PRODUCTOS_TIPO_CREDITO = m.NUM_ID_PRODUCTOS_TIPO_CREDITO
                            AND t.NUM_RANGO_PLAZO_INFERIOR = m.NUM_RANGO_PLAZO_INFERIOR AND t.NUM_RANGO_MONTO_INFERIOR = m.NUM_RANGO_MONTO_INFERIOR);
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
