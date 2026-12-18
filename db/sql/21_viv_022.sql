-- VIV_022 Cumplimiento RO Vivienda (Ajuste) (Ola 2, SF-216). GENERADO por tools/generar_sql.py desde las clases del backend; no editar a mano.
-- Tipo de parametro NUEVO (misma decision que el piloto VIV_018; pendiente de confirmar por las personas). Sin ejecutar.
-- Estilo de las tablas reales VIV_015/016: id identity, catalogos por ID (la Linea en NUM_ID_PRODUCTOS_TIPO_CREDITO),
-- STR_USUARIO_CREACION / DTM_FECHA_CREACION datetime2(3), porcentaje como fraccion DECIMAL(9,6). Estructura PROPUESTA.
IF OBJECT_ID('ADMMPP.TBL_VIV_AJU_CUMPLMNT_RO', 'U') IS NULL
    CREATE TABLE ADMMPP.TBL_VIV_AJU_CUMPLMNT_RO (
        NUM_ID_AJU_CUMPLMNT_RO           INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_VIV_AJU_CUMPLMNT_RO PRIMARY KEY,
        NUM_ID_SEGMENTO                  INT NOT NULL,   -- FK logica a ADMMPP.TBL_SEGMENTOS
        NUM_ID_PRODUCTOS_TIPO_CREDITO    INT NOT NULL,   -- FK logica a ADMMPP.TBL_VIV_LINEAS_CREDITO
        NUM_ID_DESTINO                   INT NOT NULL,   -- FK logica a ADMMPP.TBL_VIV_DESTINOS
        NUM_ID_TIPO_TASA                 INT NOT NULL,   -- FK logica a ADMMPP.TBL_TIPO_TASA_GEN
        NUM_ID_CLUSTER                   INT NOT NULL,   -- FK logica a ADMMPP.TBL_CLUSTERS
        NUM_ID_RANGO_CLUSTER             INT NOT NULL,   -- FK logica a ADMMPP.TBL_RANGOS_CLUSTER
        NUM_AJUSTE_CUMPLIMIENTO_RO       DECIMAL(9,6) NOT NULL,   -- fraccion decimal (0.125 = 12,5 %)
        STR_USUARIO_CREACION             VARCHAR(100) NOT NULL,
        DTM_FECHA_CREACION               DATETIME2(3) NOT NULL,
        CONSTRAINT UQ_VIV_AJU_CUMPLMNT_RO UNIQUE (NUM_ID_SEGMENTO, NUM_ID_PRODUCTOS_TIPO_CREDITO, NUM_ID_DESTINO, NUM_ID_TIPO_TASA, NUM_ID_CLUSTER, NUM_ID_RANGO_CLUSTER),
        CONSTRAINT CK_VIV_AJU_CUMPLMNT_RO_ACR CHECK (NUM_AJUSTE_CUMPLIMIENTO_RO BETWEEN -1 AND 1)
    );
GO

-- Vista de la grilla (VIV_022). Estandar MPP: en ADMMPP_PR, sin TOP ni ORDER BY. El orden de la HU lo aplica el repositorio. Sin ejecutar.
CREATE OR ALTER VIEW ADMMPP_PR.VW_VIV_AJU_CUMPLMNT_RO AS
SELECT c0.STR_NOMBRE AS STR_SEGMENTO,
       c1.STR_NOMBRE AS STR_LINEA,
       c2.STR_NOMBRE AS STR_DESTINO,
       c3.STR_DSCRP_TIPO AS STR_TIPO_TASA,
       c4.STR_NOMBRE AS STR_CLUSTER,
       c5.STR_NOMBRE AS STR_RANGO_CLUSTER,
       t.NUM_AJUSTE_CUMPLIMIENTO_RO AS NUM_AJUSTE_CUMPLIMIENTO_RO,
       t.DTM_FECHA_CREACION AS DTM_FECHA_CREACION,
       t.STR_USUARIO_CREACION AS STR_USUARIO_CREACION
FROM   ADMMPP.TBL_VIV_AJU_CUMPLMNT_RO t
JOIN   ADMMPP.TBL_SEGMENTOS c0 ON c0.NUM_ID_SEGMENTO = t.NUM_ID_SEGMENTO
JOIN   ADMMPP.TBL_VIV_LINEAS_CREDITO c1 ON c1.NUM_ID_LINEA = t.NUM_ID_PRODUCTOS_TIPO_CREDITO
JOIN   ADMMPP.TBL_VIV_DESTINOS c2 ON c2.NUM_ID_DESTINO = t.NUM_ID_DESTINO
JOIN   ADMMPP.TBL_TIPO_TASA_GEN c3 ON c3.NUM_ID_TIPO_TASA = t.NUM_ID_TIPO_TASA
JOIN   ADMMPP.TBL_CLUSTERS c4 ON c4.NUM_ID_CLUSTER = t.NUM_ID_CLUSTER
JOIN   ADMMPP.TBL_RANGOS_CLUSTER c5 ON c5.NUM_ID_RANGO_CLUSTER = t.NUM_ID_RANGO_CLUSTER;
GO

-- Auditoria de cargues de VIV_022 (escrita por el repositorio: el SP de cargue no audita). ESTRUCTURA PROPUESTA (el DDL real de
-- TBL_CONFIG_AUDITORIA_PARAMETROS no esta en Kora).
IF OBJECT_ID('ADMMPP.TBL_VIV_AUD_AJU_CUMPLMNT_RO', 'U') IS NULL
    CREATE TABLE ADMMPP.TBL_VIV_AUD_AJU_CUMPLMNT_RO (
        NUM_ID_AUDITORIA         BIGINT IDENTITY(1,1) NOT NULL CONSTRAINT PK_VIV_AUD_AJU_CUMPLMNT_RO PRIMARY KEY,
        DTM_FECHA_HORA           DATETIME2(0)  NOT NULL,            -- UTC
        STR_USUARIO              VARCHAR(100)  NOT NULL,
        STR_RESULTADO            VARCHAR(10)   NOT NULL CONSTRAINT CK_VIV_AUD_AJU_CUMPLMNT_RO_RES CHECK (STR_RESULTADO IN ('EXITOSO', 'RECHAZADO')),
        STR_NOMBRE_ARCHIVO       VARCHAR(260)  NULL,
        NUM_REGISTROS_NUEVOS     INT           NULL,
        NUM_REGISTROS_ANTERIORES INT           NULL,
        STR_DETALLE              NVARCHAR(2000) NULL                -- mensaje del SP (rechazo)
    );
GO

-- Cargue masivo de Cumplimiento RO Vivienda (Ajuste) (HU-VIV_022). SP NUEVO alineado a SP_MERGE_VIV_FACTOR_AJUSTE_FTP (BD real MPP): contrato, los 14 pasos en orden
-- y mensaje de duplicado S0 v2. Se sigue SOLO el patron documentado; el script del banco no se copia. Sin ejecutar.
--  * @items_json: arreglo JSON con propiedades PascalCase: Segmento, Linea, Destino, TipoTasa, Cluster, RangoCluster, AjusteCumplimientoRo, UserName, ProcessedDate.
--  * @truncate = 1 -> reemplazo total (lo usa el cargue de la HU); 0 -> solo inserta lo que no existe.
--  * Salida SIEMPRE una fila: ok, message, insertados, actualizados, afectados. Error: ok = 0, message y contadores NULL.
--    Exito: ok = 1, message NULL. Las validaciones no lanzan errores: SELECT + RETURN.
--  * Auditoria: la escribe el repositorio (app-side) con ok/message; este SP no audita.
--  * Catalogos: TBL_PRODUCTOS, TBL_PRODUCTO_PLAZOS, TBL_TIPO_TASA_GEN son reales (replica en sandbox, 10_tablas_apoyo_ola2.sql);
--    segmentos, lineas, destinos, clusters y rangos de cluster son catalogos del sandbox (sin DDL real conocido).
--  * Porcentajes: se quita %, la coma pasa a punto y se divide entre 100 (fraccion). El backend envia la fraccion de Excel como '12.5%'.
CREATE OR ALTER PROCEDURE ADMMPP_PR.SP_MERGE_VIV_AJU_CUMPLMNT_RO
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
        STR_DESTINO                      NVARCHAR(100) NULL,
        STR_TIPO_TASA                    NVARCHAR(100) NULL,
        STR_CLUSTER                      NVARCHAR(100) NULL,
        STR_RANGO_CLUSTER                NVARCHAR(100) NULL,
        NUM_AJUSTE_CUMPLIMIENTO_RO       DECIMAL(20,14) NULL,
        STR_USUARIO              NVARCHAR(100) NOT NULL,
        DTM_FECHA                DATETIME2(3)  NOT NULL
    );
    INSERT INTO #src (STR_SEGMENTO, STR_LINEA, STR_DESTINO, STR_TIPO_TASA, STR_CLUSTER, STR_RANGO_CLUSTER, NUM_AJUSTE_CUMPLIMIENTO_RO, STR_USUARIO, DTM_FECHA)
    SELECT NULLIF(LTRIM(RTRIM(j.Segmento)), ''),
           NULLIF(LTRIM(RTRIM(j.Linea)), ''),
           NULLIF(LTRIM(RTRIM(j.Destino)), ''),
           NULLIF(LTRIM(RTRIM(j.TipoTasa)), ''),
           NULLIF(LTRIM(RTRIM(j.Cluster)), ''),
           NULLIF(LTRIM(RTRIM(j.RangoCluster)), ''),
           CAST(TRY_CONVERT(DECIMAL(18,12), NULLIF(LTRIM(RTRIM(REPLACE(REPLACE(j.AjusteCumplimientoRo, '%', ''), ',', '.'))), '')) / 100.0 AS DECIMAL(20,14)),
           COALESCE(NULLIF(LTRIM(RTRIM(j.UserName)), ''), SUSER_SNAME()),
           COALESCE(TRY_CONVERT(DATETIME2(3), j.ProcessedDate), SYSDATETIME())
    FROM OPENJSON(@items_json) WITH (
        Segmento NVARCHAR(100) '$.Segmento',
        Linea NVARCHAR(100) '$.Linea',
        Destino NVARCHAR(100) '$.Destino',
        TipoTasa NVARCHAR(100) '$.TipoTasa',
        Cluster NVARCHAR(100) '$.Cluster',
        RangoCluster NVARCHAR(100) '$.RangoCluster',
        AjusteCumplimientoRo NVARCHAR(100) '$.AjusteCumplimientoRo',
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
                  OR STR_DESTINO IS NULL
                  OR STR_TIPO_TASA IS NULL
                  OR STR_CLUSTER IS NULL
                  OR STR_RANGO_CLUSTER IS NULL
                  OR NUM_AJUSTE_CUMPLIMIENTO_RO IS NULL)
    BEGIN
        SELECT CAST(0 AS BIT) AS ok, N'Verifique los campos obligatorios y sus tipos: Segmento, Línea, Destino, Tipo tasa, Clúster, Rango clúster y Ajuste Cumplimiento RO (número o porcentaje).' AS message,
               CAST(NULL AS INT) AS insertados, CAST(NULL AS INT) AS actualizados, CAST(NULL AS INT) AS afectados;
        RETURN;
    END;

    -- 5. Rangos
    IF EXISTS (SELECT 1 FROM #src WHERE NUM_AJUSTE_CUMPLIMIENTO_RO < -1 OR NUM_AJUSTE_CUMPLIMIENTO_RO > 1)
    BEGIN
        SELECT CAST(0 AS BIT) AS ok, N'El campo Ajuste Cumplimiento RO debe estar entre -100% y 100%.' AS message,
               CAST(NULL AS INT) AS insertados, CAST(NULL AS INT) AS actualizados, CAST(NULL AS INT) AS afectados;
        RETURN;
    END;
    IF EXISTS (SELECT 1 FROM #src WHERE ROUND(NUM_AJUSTE_CUMPLIMIENTO_RO, 4) <> NUM_AJUSTE_CUMPLIMIENTO_RO)
    BEGIN
        SELECT CAST(0 AS BIT) AS ok, N'El campo Ajuste Cumplimiento RO admite máximo 4 decimales.' AS message,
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
           c2.NUM_ID_DESTINO AS NUM_ID_DESTINO,
           c2.STR_NOMBRE AS STR_DESTINO,
           c3.NUM_ID_TIPO_TASA AS NUM_ID_TIPO_TASA,
           c3.STR_DSCRP_TIPO AS STR_TIPO_TASA,
           c4.NUM_ID_CLUSTER AS NUM_ID_CLUSTER,
           c4.STR_NOMBRE AS STR_CLUSTER,
           c5.NUM_ID_RANGO_CLUSTER AS NUM_ID_RANGO_CLUSTER,
           c5.STR_NOMBRE AS STR_RANGO_CLUSTER,
           s.NUM_AJUSTE_CUMPLIMIENTO_RO,
           s.STR_USUARIO,
           s.DTM_FECHA
    INTO #src_mapped
    FROM #src s
    JOIN ADMMPP.TBL_SEGMENTOS c0 ON UPPER(LTRIM(RTRIM(c0.STR_NOMBRE))) = UPPER(LTRIM(RTRIM(s.STR_SEGMENTO))) AND c0.BLN_ACTIVO = 1
    JOIN ADMMPP.TBL_VIV_LINEAS_CREDITO c1 ON UPPER(LTRIM(RTRIM(c1.STR_NOMBRE))) = UPPER(LTRIM(RTRIM(s.STR_LINEA))) AND c1.BLN_ACTIVO = 1
    JOIN ADMMPP.TBL_VIV_DESTINOS c2 ON UPPER(LTRIM(RTRIM(c2.STR_NOMBRE))) = UPPER(LTRIM(RTRIM(s.STR_DESTINO))) AND c2.BLN_ACTIVO = 1
    JOIN ADMMPP.TBL_TIPO_TASA_GEN c3 ON UPPER(LTRIM(RTRIM(c3.STR_DSCRP_TIPO))) = UPPER(LTRIM(RTRIM(s.STR_TIPO_TASA)))
    JOIN ADMMPP.TBL_CLUSTERS c4 ON UPPER(LTRIM(RTRIM(c4.STR_NOMBRE))) = UPPER(LTRIM(RTRIM(s.STR_CLUSTER))) AND c4.BLN_ACTIVO = 1
    JOIN ADMMPP.TBL_RANGOS_CLUSTER c5 ON UPPER(LTRIM(RTRIM(c5.STR_NOMBRE))) = UPPER(LTRIM(RTRIM(s.STR_RANGO_CLUSTER))) AND c5.BLN_ACTIVO = 1;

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
    SET @msg = (SELECT STRING_AGG(x.STR_DESTINO, N', ') FROM (SELECT DISTINCT s.STR_DESTINO FROM #src s
                WHERE NOT EXISTS (SELECT 1 FROM ADMMPP.TBL_VIV_DESTINOS c WHERE UPPER(LTRIM(RTRIM(c.STR_NOMBRE))) = UPPER(LTRIM(RTRIM(s.STR_DESTINO))) AND c.BLN_ACTIVO = 1)) x);
    IF @msg IS NOT NULL
    BEGIN
        SELECT CAST(0 AS BIT) AS ok, CONCAT(N'Los siguientes destinos no se encuentran parametrizados: ', @msg) AS message,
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
    SET @msg = (SELECT STRING_AGG(x.STR_CLUSTER, N', ') FROM (SELECT DISTINCT s.STR_CLUSTER FROM #src s
                WHERE NOT EXISTS (SELECT 1 FROM ADMMPP.TBL_CLUSTERS c WHERE UPPER(LTRIM(RTRIM(c.STR_NOMBRE))) = UPPER(LTRIM(RTRIM(s.STR_CLUSTER))) AND c.BLN_ACTIVO = 1)) x);
    IF @msg IS NOT NULL
    BEGIN
        SELECT CAST(0 AS BIT) AS ok, CONCAT(N'Los siguientes clústeres no se encuentran parametrizados: ', @msg) AS message,
               CAST(NULL AS INT) AS insertados, CAST(NULL AS INT) AS actualizados, CAST(NULL AS INT) AS afectados;
        RETURN;
    END;
    SET @msg = (SELECT STRING_AGG(x.STR_RANGO_CLUSTER, N', ') FROM (SELECT DISTINCT s.STR_RANGO_CLUSTER FROM #src s
                WHERE NOT EXISTS (SELECT 1 FROM ADMMPP.TBL_RANGOS_CLUSTER c WHERE UPPER(LTRIM(RTRIM(c.STR_NOMBRE))) = UPPER(LTRIM(RTRIM(s.STR_RANGO_CLUSTER))) AND c.BLN_ACTIVO = 1)) x);
    IF @msg IS NOT NULL
    BEGIN
        SELECT CAST(0 AS BIT) AS ok, CONCAT(N'Los siguientes rangos de clúster no se encuentran parametrizados: ', @msg) AS message,
               CAST(NULL AS INT) AS insertados, CAST(NULL AS INT) AS actualizados, CAST(NULL AS INT) AS afectados;
        RETURN;
    END;
    -- 10. Duplicados dentro del archivo (GROUP BY sobre la llave funcional con HAVING COUNT(*) > 1). Mensaje: S0 v2: llave completa en el orden de la HU, catalogos por descripcion, booleanos Sí/No, CONCAT sobre el primer duplicado.
    SELECT TOP (1) @msg = CONCAT(N'El registro que intenta cargar ya existe para la llave ', N'Segmento=', m.STR_SEGMENTO, N', ', N'Línea=', m.STR_LINEA, N', ', N'Destino=', m.STR_DESTINO, N', ', N'Tipo tasa=', m.STR_TIPO_TASA, N', ', N'Clúster=', m.STR_CLUSTER, N', ', N'Rango clúster=', m.STR_RANGO_CLUSTER)
    FROM #src_mapped m
    GROUP BY m.NUM_ID_SEGMENTO, m.STR_SEGMENTO, m.NUM_ID_PRODUCTOS_TIPO_CREDITO, m.STR_LINEA, m.NUM_ID_DESTINO, m.STR_DESTINO, m.NUM_ID_TIPO_TASA, m.STR_TIPO_TASA, m.NUM_ID_CLUSTER, m.STR_CLUSTER, m.NUM_ID_RANGO_CLUSTER, m.STR_RANGO_CLUSTER
    HAVING COUNT(*) > 1
    ORDER BY m.STR_SEGMENTO, m.STR_LINEA, m.STR_DESTINO, m.STR_TIPO_TASA, m.STR_CLUSTER, m.STR_RANGO_CLUSTER;
    IF @msg IS NOT NULL
    BEGIN
        SELECT CAST(0 AS BIT) AS ok, @msg AS message,
               CAST(NULL AS INT) AS insertados, CAST(NULL AS INT) AS actualizados, CAST(NULL AS INT) AS afectados;
        RETURN;
    END;
    -- 11. Duplicados contra la tabla: solo si @truncate = 0 (mismo mensaje S0 v2)
    IF ISNULL(@truncate, 0) = 0
    BEGIN
        SELECT TOP (1) @msg = CONCAT(N'El registro que intenta cargar ya existe para la llave ', N'Segmento=', m.STR_SEGMENTO, N', ', N'Línea=', m.STR_LINEA, N', ', N'Destino=', m.STR_DESTINO, N', ', N'Tipo tasa=', m.STR_TIPO_TASA, N', ', N'Clúster=', m.STR_CLUSTER, N', ', N'Rango clúster=', m.STR_RANGO_CLUSTER)
        FROM #src_mapped m
        JOIN ADMMPP.TBL_VIV_AJU_CUMPLMNT_RO t ON t.NUM_ID_SEGMENTO = m.NUM_ID_SEGMENTO AND t.NUM_ID_PRODUCTOS_TIPO_CREDITO = m.NUM_ID_PRODUCTOS_TIPO_CREDITO AND t.NUM_ID_DESTINO = m.NUM_ID_DESTINO AND t.NUM_ID_TIPO_TASA = m.NUM_ID_TIPO_TASA AND t.NUM_ID_CLUSTER = m.NUM_ID_CLUSTER AND t.NUM_ID_RANGO_CLUSTER = m.NUM_ID_RANGO_CLUSTER
        ORDER BY m.STR_SEGMENTO, m.STR_LINEA, m.STR_DESTINO, m.STR_TIPO_TASA, m.STR_CLUSTER, m.STR_RANGO_CLUSTER;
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
        IF @truncate = 1 TRUNCATE TABLE ADMMPP.TBL_VIV_AJU_CUMPLMNT_RO;   -- solo despues de pasar todas las validaciones

        -- 13. Insertar (NOT EXISTS sobre la misma llave)
        INSERT INTO ADMMPP.TBL_VIV_AJU_CUMPLMNT_RO
            (NUM_ID_SEGMENTO, NUM_ID_PRODUCTOS_TIPO_CREDITO, NUM_ID_DESTINO, NUM_ID_TIPO_TASA, NUM_ID_CLUSTER, NUM_ID_RANGO_CLUSTER, NUM_AJUSTE_CUMPLIMIENTO_RO, STR_USUARIO_CREACION, DTM_FECHA_CREACION)
        SELECT m.NUM_ID_SEGMENTO, m.NUM_ID_PRODUCTOS_TIPO_CREDITO, m.NUM_ID_DESTINO, m.NUM_ID_TIPO_TASA, m.NUM_ID_CLUSTER, m.NUM_ID_RANGO_CLUSTER, CAST(m.NUM_AJUSTE_CUMPLIMIENTO_RO AS DECIMAL(9,6)), m.STR_USUARIO, m.DTM_FECHA
        FROM #src_mapped m
        WHERE NOT EXISTS (SELECT 1 FROM ADMMPP.TBL_VIV_AJU_CUMPLMNT_RO t WHERE t.NUM_ID_SEGMENTO = m.NUM_ID_SEGMENTO AND t.NUM_ID_PRODUCTOS_TIPO_CREDITO = m.NUM_ID_PRODUCTOS_TIPO_CREDITO AND t.NUM_ID_DESTINO = m.NUM_ID_DESTINO AND t.NUM_ID_TIPO_TASA = m.NUM_ID_TIPO_TASA AND t.NUM_ID_CLUSTER = m.NUM_ID_CLUSTER AND t.NUM_ID_RANGO_CLUSTER = m.NUM_ID_RANGO_CLUSTER);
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
