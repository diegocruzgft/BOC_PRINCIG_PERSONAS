-- VIV_019 Otros ingresos y egresos Vivienda (Ola 2, SF-216). GENERADO por tools/generar_sql.py desde las clases del backend; no editar a mano.
-- Tipo de parametro NUEVO (misma decision que el piloto VIV_018; pendiente de confirmar por las personas). Sin ejecutar.
-- Estilo de las tablas reales VIV_015/016: id identity, catalogos por ID (la Linea en NUM_ID_PRODUCTOS_TIPO_CREDITO),
-- STR_USUARIO_CREACION / DTM_FECHA_CREACION datetime2(3), porcentaje como fraccion DECIMAL(9,6). Estructura PROPUESTA.
IF OBJECT_ID('ADMMPP.TBL_VIV_OTROS_ING_EGR', 'U') IS NULL
    CREATE TABLE ADMMPP.TBL_VIV_OTROS_ING_EGR (
        NUM_ID_OTROS_ING_EGR             INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_VIV_OTROS_ING_EGR PRIMARY KEY,
        NUM_ID_SEGMENTO                  INT NOT NULL,   -- FK logica a ADMMPP.TBL_SEGMENTOS
        NUM_ID_PRODUCTOS_TIPO_CREDITO    INT NOT NULL,   -- FK logica a ADMMPP.TBL_VIV_LINEAS_CREDITO
        NUM_RANGO_PLAZO_INFERIOR         INT NOT NULL,
        NUM_RANGO_MONTO_INFERIOR         BIGINT NOT NULL,
        NUM_OTROS_INGRESOS_EGRESOS_EA    DECIMAL(9,6) NOT NULL,   -- fraccion decimal (0.125 = 12,5 %)
        STR_USUARIO_CREACION             VARCHAR(100) NOT NULL,
        DTM_FECHA_CREACION               DATETIME2(3) NOT NULL,
        CONSTRAINT UQ_VIV_OTROS_ING_EGR UNIQUE (NUM_ID_SEGMENTO, NUM_ID_PRODUCTOS_TIPO_CREDITO, NUM_RANGO_PLAZO_INFERIOR, NUM_RANGO_MONTO_INFERIOR),
        CONSTRAINT CK_VIV_OTROS_ING_EGR_RPI CHECK (NUM_RANGO_PLAZO_INFERIOR >= 0),
        CONSTRAINT CK_VIV_OTROS_ING_EGR_RMI CHECK (NUM_RANGO_MONTO_INFERIOR >= 0),
        CONSTRAINT CK_VIV_OTROS_ING_EGR_OIEE CHECK (NUM_OTROS_INGRESOS_EGRESOS_EA BETWEEN -1 AND 1)
    );
-- El plazo se valida en el procedimiento contra ADMMPP.TBL_PRODUCTO_PLAZOS (no lleva FK).
GO

-- Vista de la grilla (VIV_019). Estandar MPP: en ADMMPP_PR, sin TOP ni ORDER BY. El orden de la HU lo aplica el repositorio. Sin ejecutar.
CREATE OR ALTER VIEW ADMMPP_PR.VW_VIV_OTROS_ING_EGR AS
SELECT c0.STR_NOMBRE AS STR_SEGMENTO,
       c1.STR_NOMBRE AS STR_LINEA,
       t.NUM_RANGO_PLAZO_INFERIOR AS NUM_RANGO_PLAZO_INFERIOR,
       t.NUM_RANGO_MONTO_INFERIOR AS NUM_RANGO_MONTO_INFERIOR,
       t.NUM_OTROS_INGRESOS_EGRESOS_EA AS NUM_OTROS_INGRESOS_EGRESOS_EA,
       t.DTM_FECHA_CREACION AS DTM_FECHA_CREACION,
       t.STR_USUARIO_CREACION AS STR_USUARIO_CREACION
FROM   ADMMPP.TBL_VIV_OTROS_ING_EGR t
JOIN   ADMMPP.TBL_SEGMENTOS c0 ON c0.NUM_ID_SEGMENTO = t.NUM_ID_SEGMENTO
JOIN   ADMMPP.TBL_VIV_LINEAS_CREDITO c1 ON c1.NUM_ID_LINEA = t.NUM_ID_PRODUCTOS_TIPO_CREDITO;
GO

-- Auditoria de cargues de VIV_019 (escrita por el repositorio: el SP de cargue no audita). ESTRUCTURA PROPUESTA (el DDL real de
-- TBL_CONFIG_AUDITORIA_PARAMETROS no esta en Kora).
IF OBJECT_ID('ADMMPP.TBL_VIV_AUD_OTROS_ING_EGR', 'U') IS NULL
    CREATE TABLE ADMMPP.TBL_VIV_AUD_OTROS_ING_EGR (
        NUM_ID_AUDITORIA         BIGINT IDENTITY(1,1) NOT NULL CONSTRAINT PK_VIV_AUD_OTROS_ING_EGR PRIMARY KEY,
        DTM_FECHA_HORA           DATETIME2(0)  NOT NULL,            -- UTC
        STR_USUARIO              VARCHAR(100)  NOT NULL,
        STR_RESULTADO            VARCHAR(10)   NOT NULL CONSTRAINT CK_VIV_AUD_OTROS_ING_EGR_RES CHECK (STR_RESULTADO IN ('EXITOSO', 'RECHAZADO')),
        STR_NOMBRE_ARCHIVO       VARCHAR(260)  NULL,
        NUM_REGISTROS_NUEVOS     INT           NULL,
        NUM_REGISTROS_ANTERIORES INT           NULL,
        STR_DETALLE              NVARCHAR(2000) NULL                -- mensaje del SP (rechazo)
    );
GO

-- Cargue masivo de Otros ingresos y egresos Vivienda (HU-VIV_019). SP NUEVO alineado a SP_MERGE_VIV_FACTOR_AJUSTE_FTP (BD real MPP): contrato, los 14 pasos en orden
-- y mensaje de duplicado S0 v2. Se sigue SOLO el patron documentado; el script del banco no se copia. Sin ejecutar.
--  * @items_json: arreglo JSON con propiedades PascalCase: Segmento, Linea, RangoPlazoInferior, RangoMontoInferior, OtrosIngresosEgresosEa, Producto, UserName, ProcessedDate.
--  * @truncate = 1 -> reemplazo total (lo usa el cargue de la HU); 0 -> solo inserta lo que no existe.
--  * Salida SIEMPRE una fila: ok, message, insertados, actualizados, afectados. Error: ok = 0, message y contadores NULL.
--    Exito: ok = 1, message NULL. Las validaciones no lanzan errores: SELECT + RETURN.
--  * Auditoria: la escribe el repositorio (app-side) con ok/message; este SP no audita.
--  * Catalogos: TBL_PRODUCTOS, TBL_PRODUCTO_PLAZOS, TBL_TIPO_TASA_GEN son reales (replica en sandbox, 10_tablas_apoyo_ola2.sql);
--    segmentos, lineas, destinos, clusters y rangos de cluster son catalogos del sandbox (sin DDL real conocido).
--  * Porcentajes: se quita %, la coma pasa a punto y se divide entre 100 (fraccion). El backend envia la fraccion de Excel como '12.5%'.
CREATE OR ALTER PROCEDURE ADMMPP_PR.SP_MERGE_VIV_OTROS_ING_EGR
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
        STR_PRODUCTO             NVARCHAR(100) NULL,
        STR_SEGMENTO                     NVARCHAR(100) NULL,
        STR_LINEA                        NVARCHAR(100) NULL,
        NUM_RANGO_PLAZO_INFERIOR         INT NULL,
        NUM_RANGO_MONTO_INFERIOR         BIGINT NULL,
        NUM_OTROS_INGRESOS_EGRESOS_EA    DECIMAL(20,14) NULL,
        STR_USUARIO              NVARCHAR(100) NOT NULL,
        DTM_FECHA                DATETIME2(3)  NOT NULL
    );
    INSERT INTO #src (STR_PRODUCTO, STR_SEGMENTO, STR_LINEA, NUM_RANGO_PLAZO_INFERIOR, NUM_RANGO_MONTO_INFERIOR, NUM_OTROS_INGRESOS_EGRESOS_EA, STR_USUARIO, DTM_FECHA)
    SELECT NULLIF(LTRIM(RTRIM(j.Producto)), ''),
           NULLIF(LTRIM(RTRIM(j.Segmento)), ''),
           NULLIF(LTRIM(RTRIM(j.Linea)), ''),
           TRY_CONVERT(INT, NULLIF(LTRIM(RTRIM(j.RangoPlazoInferior)), '')),
           TRY_CONVERT(BIGINT, NULLIF(LTRIM(RTRIM(j.RangoMontoInferior)), '')),
           CAST(ROUND(TRY_CONVERT(DECIMAL(18,12), NULLIF(LTRIM(RTRIM(REPLACE(REPLACE(j.OtrosIngresosEgresosEa, '%', ''), ',', '.'))), '')) / 100.0, 4) AS DECIMAL(20,14)),
           COALESCE(NULLIF(LTRIM(RTRIM(j.UserName)), ''), SUSER_SNAME()),
           COALESCE(TRY_CONVERT(DATETIME2(3), j.ProcessedDate), SYSDATETIME())
    FROM OPENJSON(@items_json) WITH (
        Producto NVARCHAR(100) '$.Producto',
        Segmento NVARCHAR(100) '$.Segmento',
        Linea NVARCHAR(100) '$.Linea',
        RangoPlazoInferior NVARCHAR(100) '$.RangoPlazoInferior',
        RangoMontoInferior NVARCHAR(100) '$.RangoMontoInferior',
        OtrosIngresosEgresosEa NVARCHAR(100) '$.OtrosIngresosEgresosEa',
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
                  OR STR_SEGMENTO IS NULL
                  OR STR_LINEA IS NULL
                  OR NUM_RANGO_PLAZO_INFERIOR IS NULL
                  OR NUM_RANGO_MONTO_INFERIOR IS NULL
                  OR NUM_OTROS_INGRESOS_EGRESOS_EA IS NULL
                  OR NUM_RANGO_PLAZO_INFERIOR <= 0)
    BEGIN
        SELECT CAST(0 AS BIT) AS ok, N'Verifique los campos obligatorios y sus tipos: Segmento, Línea, Rango plazo inferior (entero mayor a 0), Rango monto inferior (entero) y Otros ingresos y egresos EA (número o porcentaje).' AS message,
               CAST(NULL AS INT) AS insertados, CAST(NULL AS INT) AS actualizados, CAST(NULL AS INT) AS afectados;
        RETURN;
    END;

    -- 5. Rangos
    IF EXISTS (SELECT 1 FROM #src WHERE NUM_RANGO_PLAZO_INFERIOR < 0)
    BEGIN
        SELECT CAST(0 AS BIT) AS ok, N'El campo Rango plazo inferior debe ser mayor o igual a 0.' AS message,
               CAST(NULL AS INT) AS insertados, CAST(NULL AS INT) AS actualizados, CAST(NULL AS INT) AS afectados;
        RETURN;
    END;
    IF EXISTS (SELECT 1 FROM #src WHERE NUM_RANGO_MONTO_INFERIOR < 0)
    BEGIN
        SELECT CAST(0 AS BIT) AS ok, N'El campo Rango monto inferior debe ser mayor o igual a 0.' AS message,
               CAST(NULL AS INT) AS insertados, CAST(NULL AS INT) AS actualizados, CAST(NULL AS INT) AS afectados;
        RETURN;
    END;
    IF EXISTS (SELECT 1 FROM #src WHERE NUM_OTROS_INGRESOS_EGRESOS_EA < -1 OR NUM_OTROS_INGRESOS_EGRESOS_EA > 1)
    BEGIN
        SELECT CAST(0 AS BIT) AS ok, N'El campo Otros ingresos y egresos EA debe estar entre -100% y 100%.' AS message,
               CAST(NULL AS INT) AS insertados, CAST(NULL AS INT) AS actualizados, CAST(NULL AS INT) AS afectados;
        RETURN;
    END;

    -- 6. Mapeo a catalogos (#src_mapped): descripcion -> ID con INNER JOIN comparando UPPER(LTRIM(RTRIM(...))).
    --    Se guarda la descripcion canonica del catalogo (la que se muestra en los mensajes).
    SELECT s.NUM_FILA,
           pv.NUM_ID_PRODUCTO,
           pv.STR_DESCRIPCION AS STR_PRODUCTO,
           c0.NUM_ID_SEGMENTO AS NUM_ID_SEGMENTO,
           c0.STR_NOMBRE AS STR_SEGMENTO,
           c1.NUM_ID_LINEA AS NUM_ID_PRODUCTOS_TIPO_CREDITO,
           c1.STR_NOMBRE AS STR_LINEA,
           s.NUM_RANGO_PLAZO_INFERIOR,
           s.NUM_RANGO_MONTO_INFERIOR,
           s.NUM_OTROS_INGRESOS_EGRESOS_EA,
           s.STR_USUARIO,
           s.DTM_FECHA
    INTO #src_mapped
    FROM #src s
    JOIN ADMMPP.TBL_PRODUCTOS pv ON UPPER(LTRIM(RTRIM(pv.STR_DESCRIPCION))) = UPPER(LTRIM(RTRIM(s.STR_PRODUCTO)))
    JOIN ADMMPP.TBL_SEGMENTOS c0 ON UPPER(LTRIM(RTRIM(c0.STR_NOMBRE))) = UPPER(LTRIM(RTRIM(s.STR_SEGMENTO))) AND c0.BLN_ACTIVO = 1
    JOIN ADMMPP.TBL_VIV_LINEAS_CREDITO c1 ON UPPER(LTRIM(RTRIM(c1.STR_NOMBRE))) = UPPER(LTRIM(RTRIM(s.STR_LINEA))) AND c1.BLN_ACTIVO = 1;

    -- 7. Catalogos principales no encontrados (lista con STRING_AGG)
    SET @msg = (SELECT STRING_AGG(x.STR_PRODUCTO, N', ') FROM (SELECT DISTINCT s.STR_PRODUCTO FROM #src s
                WHERE NOT EXISTS (SELECT 1 FROM ADMMPP.TBL_PRODUCTOS c WHERE UPPER(LTRIM(RTRIM(c.STR_DESCRIPCION))) = UPPER(LTRIM(RTRIM(s.STR_PRODUCTO))))) x);
    IF @msg IS NOT NULL
    BEGIN
        SELECT CAST(0 AS BIT) AS ok, CONCAT(N'Los siguientes productos no se encuentran parametrizados: ', @msg) AS message,
               CAST(NULL AS INT) AS insertados, CAST(NULL AS INT) AS actualizados, CAST(NULL AS INT) AS afectados;
        RETURN;
    END;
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
    -- 9. Plazo por producto contra ADMMPP.TBL_PRODUCTO_PLAZOS (NUM_PLAZO concatenado con ';', separado con STRING_SPLIT)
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
    -- 10. Duplicados dentro del archivo (GROUP BY sobre la llave funcional con HAVING COUNT(*) > 1). Mensaje: S0 v2: llave completa en el orden de la HU, catalogos por descripcion, booleanos Sí/No, CONCAT sobre el primer duplicado.
    SELECT TOP (1) @msg = CONCAT(N'El registro que intenta cargar ya existe para la llave ', N'Segmento=', m.STR_SEGMENTO, N', ', N'Línea=', m.STR_LINEA, N', ', N'Rango plazo inferior=', m.NUM_RANGO_PLAZO_INFERIOR, N', ', N'Rango monto inferior=', m.NUM_RANGO_MONTO_INFERIOR)
    FROM #src_mapped m
    GROUP BY m.NUM_ID_SEGMENTO, m.STR_SEGMENTO, m.NUM_ID_PRODUCTOS_TIPO_CREDITO, m.STR_LINEA, m.NUM_RANGO_PLAZO_INFERIOR, m.NUM_RANGO_MONTO_INFERIOR
    HAVING COUNT(*) > 1
    ORDER BY m.STR_SEGMENTO, m.STR_LINEA, m.NUM_RANGO_PLAZO_INFERIOR, m.NUM_RANGO_MONTO_INFERIOR;
    IF @msg IS NOT NULL
    BEGIN
        SELECT CAST(0 AS BIT) AS ok, @msg AS message,
               CAST(NULL AS INT) AS insertados, CAST(NULL AS INT) AS actualizados, CAST(NULL AS INT) AS afectados;
        RETURN;
    END;
    -- 11. Duplicados contra la tabla: solo si @truncate = 0 (mismo mensaje S0 v2)
    IF ISNULL(@truncate, 0) = 0
    BEGIN
        SELECT TOP (1) @msg = CONCAT(N'El registro que intenta cargar ya existe para la llave ', N'Segmento=', m.STR_SEGMENTO, N', ', N'Línea=', m.STR_LINEA, N', ', N'Rango plazo inferior=', m.NUM_RANGO_PLAZO_INFERIOR, N', ', N'Rango monto inferior=', m.NUM_RANGO_MONTO_INFERIOR)
        FROM #src_mapped m
        JOIN ADMMPP.TBL_VIV_OTROS_ING_EGR t ON t.NUM_ID_SEGMENTO = m.NUM_ID_SEGMENTO AND t.NUM_ID_PRODUCTOS_TIPO_CREDITO = m.NUM_ID_PRODUCTOS_TIPO_CREDITO AND t.NUM_RANGO_PLAZO_INFERIOR = m.NUM_RANGO_PLAZO_INFERIOR AND t.NUM_RANGO_MONTO_INFERIOR = m.NUM_RANGO_MONTO_INFERIOR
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
        IF @truncate = 1 TRUNCATE TABLE ADMMPP.TBL_VIV_OTROS_ING_EGR;   -- solo despues de pasar todas las validaciones

        -- 13. Insertar (NOT EXISTS sobre la misma llave)
        INSERT INTO ADMMPP.TBL_VIV_OTROS_ING_EGR
            (NUM_ID_SEGMENTO, NUM_ID_PRODUCTOS_TIPO_CREDITO, NUM_RANGO_PLAZO_INFERIOR, NUM_RANGO_MONTO_INFERIOR, NUM_OTROS_INGRESOS_EGRESOS_EA, STR_USUARIO_CREACION, DTM_FECHA_CREACION)
        SELECT m.NUM_ID_SEGMENTO, m.NUM_ID_PRODUCTOS_TIPO_CREDITO, m.NUM_RANGO_PLAZO_INFERIOR, m.NUM_RANGO_MONTO_INFERIOR, CAST(m.NUM_OTROS_INGRESOS_EGRESOS_EA AS DECIMAL(9,6)), m.STR_USUARIO, m.DTM_FECHA
        FROM #src_mapped m
        WHERE NOT EXISTS (SELECT 1 FROM ADMMPP.TBL_VIV_OTROS_ING_EGR t WHERE t.NUM_ID_SEGMENTO = m.NUM_ID_SEGMENTO AND t.NUM_ID_PRODUCTOS_TIPO_CREDITO = m.NUM_ID_PRODUCTOS_TIPO_CREDITO AND t.NUM_RANGO_PLAZO_INFERIOR = m.NUM_RANGO_PLAZO_INFERIOR AND t.NUM_RANGO_MONTO_INFERIOR = m.NUM_RANGO_MONTO_INFERIOR);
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
