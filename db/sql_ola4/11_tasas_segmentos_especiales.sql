-- HU TO_114. SANDBOX, SIN EJECUTAR. Objetos propios del sandbox. Los REALES (codigo no disponible) son
-- SP_MERGE_SEGMENTOS_ESPECIALES y VW_DETALLES_SEGMENTOS_ESPEC: ESTE SCRIPT NO LOS MODIFICA. El cambio que necesitaria el SP real
-- (borrado total en cada cargue) esta como PROPUESTA en docs/ola4/OLA4_CAMBIOS_POR_CAPA.md, pendiente de aprobacion del equipo.
-- El SP de abajo es un SUSTITUTO DE SANDBOX del SP real (firma y salida reales desconocidas): sigue el contrato y los 14 pasos de
-- SP_MERGE_VIV_FACTOR_AJUSTE_FTP para que el backend se pruebe contra el mismo contrato.
-- Estandar MPP: tabla en ADMMPP, vista y SP en ADMMPP_PR, columnas con prefijo de tipo, nombres <= 30, vista sin TOP.
IF OBJECT_ID('ADMMPP.TBL_TASAS_SEG_ESPECIALES', 'U') IS NULL
    CREATE TABLE ADMMPP.TBL_TASAS_SEG_ESPECIALES (
        NUM_ID_TASA_SEG_ESPECIAL INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_TASAS_SEG_ESPECIALES PRIMARY KEY,
        STR_SEGMENTO_ESPECIAL VARCHAR(100) NOT NULL, STR_SEGMENTO VARCHAR(100) NOT NULL, STR_DESTINO VARCHAR(100) NOT NULL,
        STR_SEGURO_CUOTA_PROTEGIDA VARCHAR(50) NOT NULL, STR_SEGURO_VIVE_LA_VIDA VARCHAR(50) NOT NULL,
        NUM_TASA_ESPECIAL_MV DECIMAL(9,4) NOT NULL, STR_FECHA_VIGENCIA VARCHAR(30) NOT NULL, STR_ESTADO VARCHAR(30) NOT NULL, -- tipos: Q-114-3
        DTM_FECHA_CARGUE DATETIME2(0) NOT NULL, STR_USUARIO_CARGUE VARCHAR(100) NOT NULL);
GO
-- Vista de la grilla: columnas de la tabla, sin TOP ni ORDER BY (el repositorio ordena por los 5 campos de la HU y pagina)
CREATE OR ALTER VIEW ADMMPP_PR.VW_TASAS_SEG_ESPECIALES AS
SELECT STR_SEGMENTO_ESPECIAL, STR_SEGMENTO, STR_DESTINO, STR_SEGURO_CUOTA_PROTEGIDA, STR_SEGURO_VIVE_LA_VIDA,
       NUM_TASA_ESPECIAL_MV, STR_FECHA_VIGENCIA, STR_ESTADO, DTM_FECHA_CARGUE, STR_USUARIO_CARGUE
FROM ADMMPP.TBL_TASAS_SEG_ESPECIALES;
GO
-- SP_MERGE_TASAS_SEG_ESPECIALES: SUSTITUTO DE SANDBOX de SP_MERGE_SEGMENTOS_ESPECIALES (real, NO modificado, script no disponible).
-- Sigue el patron documentado de SP_MERGE_VIV_FACTOR_AJUSTE_FTP (contrato de salida y 14 pasos en orden). SQL escrito y NO ejecutado.
--  * @items_json: arreglo JSON con propiedades PascalCase: SegmentoEspecial, Segmento, Destino, SeguroCuotaProtegida,
--    SeguroViveLaVida, TasaEspecialMv, FechaVigencia, Estado, UserName, ProcessedDate.
--  * @truncate = 1 -> borrado total (lo usa el cargue de la HU, criterio 2: todo o nada); 0 -> solo agrega lo que no existe.
--  * Salida SIEMPRE una fila: ok, message, insertados, actualizados, afectados. Error: ok = 0, message y contadores NULL.
--    Exito: ok = 1, message NULL. Las validaciones no lanzan errores: SELECT + RETURN.
--  * Pasos 9, 10 y 11 NO APLICAN: la HU no tiene plazo por producto (9) y no define la llave unica (10 y 11, pregunta Q-114-1). No hay
--    mensaje de duplicado. Paso 13: sin llave, el NOT EXISTS compara las 8 columnas de datos (solo se evalua si @truncate = 0).
--  * Catalogos (paso 6 a 8): TBL_SEGMENTOS_ESPECIALES, TBL_SEGMENTOS y TBL_DESTINOS son del sandbox (sin DDL real conocido: TO_094..TO_101).
--    La tabla guarda la descripcion canonica del catalogo (no el id), como el modelo previo de la HU.
--  * TasaEspecialMv: se quita %, la coma pasa a punto; SIN dividir entre 100 (formato y escala por definir, Q-114-2).
--  * Auditoria de cargues: la hace el repositorio (app-side); este SP no audita.
CREATE OR ALTER PROCEDURE ADMMPP_PR.SP_MERGE_TASAS_SEG_ESPECIALES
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
        NUM_FILA                   INT IDENTITY(1,1) NOT NULL,
        STR_SEGMENTO_ESPECIAL      NVARCHAR(100) NULL,
        STR_SEGMENTO               NVARCHAR(100) NULL,
        STR_DESTINO                NVARCHAR(100) NULL,
        STR_SEGURO_CUOTA_PROTEGIDA NVARCHAR(50)  NULL,
        STR_SEGURO_VIVE_LA_VIDA    NVARCHAR(50)  NULL,
        NUM_TASA_ESPECIAL_MV       DECIMAL(9,4)  NULL,
        STR_FECHA_VIGENCIA         NVARCHAR(30)  NULL,
        STR_ESTADO                 NVARCHAR(30)  NULL,
        STR_USUARIO                NVARCHAR(100) NOT NULL,
        DTM_FECHA                  DATETIME2(3)  NOT NULL
    );
    INSERT INTO #src (STR_SEGMENTO_ESPECIAL, STR_SEGMENTO, STR_DESTINO, STR_SEGURO_CUOTA_PROTEGIDA, STR_SEGURO_VIVE_LA_VIDA,
                      NUM_TASA_ESPECIAL_MV, STR_FECHA_VIGENCIA, STR_ESTADO, STR_USUARIO, DTM_FECHA)
    SELECT NULLIF(LTRIM(RTRIM(j.SegmentoEspecial)), ''),
           NULLIF(LTRIM(RTRIM(j.Segmento)), ''),
           NULLIF(LTRIM(RTRIM(j.Destino)), ''),
           NULLIF(LTRIM(RTRIM(j.SeguroCuotaProtegida)), ''),
           NULLIF(LTRIM(RTRIM(j.SeguroViveLaVida)), ''),
           TRY_CONVERT(DECIMAL(9,4), NULLIF(LTRIM(RTRIM(REPLACE(REPLACE(j.TasaEspecialMv, '%', ''), ',', '.'))), '')),
           NULLIF(LTRIM(RTRIM(j.FechaVigencia)), ''),
           NULLIF(LTRIM(RTRIM(j.Estado)), ''),
           COALESCE(NULLIF(LTRIM(RTRIM(j.UserName)), ''), SUSER_SNAME()),
           COALESCE(TRY_CONVERT(DATETIME2(3), j.ProcessedDate), SYSDATETIME())
    FROM OPENJSON(@items_json) WITH (
        SegmentoEspecial     NVARCHAR(100) '$.SegmentoEspecial',
        Segmento             NVARCHAR(100) '$.Segmento',
        Destino              NVARCHAR(100) '$.Destino',
        SeguroCuotaProtegida NVARCHAR(50)  '$.SeguroCuotaProtegida',
        SeguroViveLaVida     NVARCHAR(50)  '$.SeguroViveLaVida',
        TasaEspecialMv       NVARCHAR(50)  '$.TasaEspecialMv',
        FechaVigencia        NVARCHAR(30)  '$.FechaVigencia',
        Estado               NVARCHAR(30)  '$.Estado',
        UserName             NVARCHAR(100) '$.UserName',
        ProcessedDate        NVARCHAR(40)  '$.ProcessedDate'
    ) j;

    -- 3. Archivo sin registros
    IF NOT EXISTS (SELECT 1 FROM #src)
    BEGIN
        SELECT CAST(0 AS BIT) AS ok, N'No se encontraron registros para procesar.' AS message,
               CAST(NULL AS INT) AS insertados, CAST(NULL AS INT) AS actualizados, CAST(NULL AS INT) AS afectados;
        RETURN;
    END;

    -- 4. Obligatorios y tipos (la celda vacia es error; la tasa debe ser numerica)
    IF EXISTS (SELECT 1 FROM #src WHERE STR_SEGMENTO_ESPECIAL IS NULL OR STR_SEGMENTO IS NULL OR STR_DESTINO IS NULL
                  OR STR_SEGURO_CUOTA_PROTEGIDA IS NULL OR STR_SEGURO_VIVE_LA_VIDA IS NULL OR NUM_TASA_ESPECIAL_MV IS NULL
                  OR STR_FECHA_VIGENCIA IS NULL OR STR_ESTADO IS NULL)
    BEGIN
        SELECT CAST(0 AS BIT) AS ok,
               N'Verifique los campos obligatorios y sus tipos: Segmento especial, Segmento, Destino, Seguro cuota protegida, Seguro vive la vida, Tasa especial MV (número), Fecha vigencia y Estado.' AS message,
               CAST(NULL AS INT) AS insertados, CAST(NULL AS INT) AS actualizados, CAST(NULL AS INT) AS afectados;
        RETURN;
    END;

    -- 5. Rango: la tasa debe ser mayor o igual a 0 (unica regla conocida, Q-114-2)
    IF EXISTS (SELECT 1 FROM #src WHERE NUM_TASA_ESPECIAL_MV < 0)
    BEGIN
        SELECT CAST(0 AS BIT) AS ok, N'La tasa especial MV debe ser mayor o igual a 0.' AS message,
               CAST(NULL AS INT) AS insertados, CAST(NULL AS INT) AS actualizados, CAST(NULL AS INT) AS afectados;
        RETURN;
    END;

    -- 6. Mapeo a catalogos (#src_mapped): descripcion -> ID con INNER JOIN y UPPER(LTRIM(RTRIM(...))).
    --    Se guarda la descripcion canonica del catalogo.
    SELECT s.NUM_FILA, se.NUM_ID_SEGMENTO_ESPECIAL, se.STR_NOMBRE AS STR_SEGMENTO_ESPECIAL,
           g.NUM_ID_SEGMENTO, g.STR_NOMBRE AS STR_SEGMENTO, d.NUM_ID_DESTINO, d.STR_NOMBRE AS STR_DESTINO,
           s.STR_SEGURO_CUOTA_PROTEGIDA, s.STR_SEGURO_VIVE_LA_VIDA, s.NUM_TASA_ESPECIAL_MV, s.STR_FECHA_VIGENCIA, s.STR_ESTADO,
           s.STR_USUARIO, s.DTM_FECHA
    INTO #src_mapped
    FROM #src s
    JOIN ADMMPP.TBL_SEGMENTOS_ESPECIALES se ON UPPER(LTRIM(RTRIM(se.STR_NOMBRE))) = UPPER(LTRIM(RTRIM(s.STR_SEGMENTO_ESPECIAL))) AND se.BLN_ACTIVO = 1
    JOIN ADMMPP.TBL_SEGMENTOS g             ON UPPER(LTRIM(RTRIM(g.STR_NOMBRE)))  = UPPER(LTRIM(RTRIM(s.STR_SEGMENTO)))          AND g.BLN_ACTIVO = 1
    JOIN ADMMPP.TBL_DESTINOS d              ON UPPER(LTRIM(RTRIM(d.STR_NOMBRE)))  = UPPER(LTRIM(RTRIM(s.STR_DESTINO)))           AND d.BLN_ACTIVO = 1;

    -- 7. Segmentos especiales y segmentos no encontrados (lista con STRING_AGG)
    SET @msg = (SELECT STRING_AGG(x.STR_SEGMENTO_ESPECIAL, N', ') WITHIN GROUP (ORDER BY x.STR_SEGMENTO_ESPECIAL)
                FROM (SELECT DISTINCT s.STR_SEGMENTO_ESPECIAL FROM #src s
                      WHERE NOT EXISTS (SELECT 1 FROM ADMMPP.TBL_SEGMENTOS_ESPECIALES se
                                        WHERE UPPER(LTRIM(RTRIM(se.STR_NOMBRE))) = UPPER(LTRIM(RTRIM(s.STR_SEGMENTO_ESPECIAL))) AND se.BLN_ACTIVO = 1)) x);
    IF @msg IS NOT NULL
    BEGIN
        SELECT CAST(0 AS BIT) AS ok, CONCAT(N'Los siguientes segmentos especiales no se encuentran parametrizados: ', @msg) AS message,
               CAST(NULL AS INT) AS insertados, CAST(NULL AS INT) AS actualizados, CAST(NULL AS INT) AS afectados;
        RETURN;
    END;
    SET @msg = (SELECT STRING_AGG(x.STR_SEGMENTO, N', ') WITHIN GROUP (ORDER BY x.STR_SEGMENTO)
                FROM (SELECT DISTINCT s.STR_SEGMENTO FROM #src s
                      WHERE NOT EXISTS (SELECT 1 FROM ADMMPP.TBL_SEGMENTOS g
                                        WHERE UPPER(LTRIM(RTRIM(g.STR_NOMBRE))) = UPPER(LTRIM(RTRIM(s.STR_SEGMENTO))) AND g.BLN_ACTIVO = 1)) x);
    IF @msg IS NOT NULL
    BEGIN
        SELECT CAST(0 AS BIT) AS ok, CONCAT(N'Los siguientes segmentos no se encuentran parametrizados: ', @msg) AS message,
               CAST(NULL AS INT) AS insertados, CAST(NULL AS INT) AS actualizados, CAST(NULL AS INT) AS afectados;
        RETURN;
    END;

    -- 8. Destinos no encontrados
    SET @msg = (SELECT STRING_AGG(x.STR_DESTINO, N', ') WITHIN GROUP (ORDER BY x.STR_DESTINO)
                FROM (SELECT DISTINCT s.STR_DESTINO FROM #src s
                      WHERE NOT EXISTS (SELECT 1 FROM ADMMPP.TBL_DESTINOS d
                                        WHERE UPPER(LTRIM(RTRIM(d.STR_NOMBRE))) = UPPER(LTRIM(RTRIM(s.STR_DESTINO))) AND d.BLN_ACTIVO = 1)) x);
    IF @msg IS NOT NULL
    BEGIN
        SELECT CAST(0 AS BIT) AS ok, CONCAT(N'Los siguientes destinos no se encuentran parametrizados: ', @msg) AS message,
               CAST(NULL AS INT) AS insertados, CAST(NULL AS INT) AS actualizados, CAST(NULL AS INT) AS afectados;
        RETURN;
    END;

    -- 9. Plazo por producto: NO APLICA (la HU no tiene producto ni plazo)
    -- 10. Duplicados en el archivo: NO APLICA (llave unica no definida, Q-114-1)
    -- 11. Duplicados contra la tabla: NO APLICA (idem)

    -- 12 a 14. Transaccion, insercion y salida
    BEGIN TRY
        BEGIN TRANSACTION;
        IF @truncate = 1 TRUNCATE TABLE ADMMPP.TBL_TASAS_SEG_ESPECIALES;   -- solo despues de pasar todas las validaciones

        -- 13. Insertar (con @truncate = 1 la tabla esta vacia: entra todo; con 0, NOT EXISTS sobre las 8 columnas de datos)
        INSERT INTO ADMMPP.TBL_TASAS_SEG_ESPECIALES
            (STR_SEGMENTO_ESPECIAL, STR_SEGMENTO, STR_DESTINO, STR_SEGURO_CUOTA_PROTEGIDA, STR_SEGURO_VIVE_LA_VIDA,
             NUM_TASA_ESPECIAL_MV, STR_FECHA_VIGENCIA, STR_ESTADO, DTM_FECHA_CARGUE, STR_USUARIO_CARGUE)
        SELECT m.STR_SEGMENTO_ESPECIAL, m.STR_SEGMENTO, m.STR_DESTINO, m.STR_SEGURO_CUOTA_PROTEGIDA, m.STR_SEGURO_VIVE_LA_VIDA,
               m.NUM_TASA_ESPECIAL_MV, m.STR_FECHA_VIGENCIA, m.STR_ESTADO, CAST(m.DTM_FECHA AS DATETIME2(0)), m.STR_USUARIO
        FROM #src_mapped m
        WHERE NOT EXISTS (SELECT 1 FROM ADMMPP.TBL_TASAS_SEG_ESPECIALES t
                          WHERE t.STR_SEGMENTO_ESPECIAL = m.STR_SEGMENTO_ESPECIAL AND t.STR_SEGMENTO = m.STR_SEGMENTO
                            AND t.STR_DESTINO = m.STR_DESTINO AND t.STR_SEGURO_CUOTA_PROTEGIDA = m.STR_SEGURO_CUOTA_PROTEGIDA
                            AND t.STR_SEGURO_VIVE_LA_VIDA = m.STR_SEGURO_VIVE_LA_VIDA AND t.NUM_TASA_ESPECIAL_MV = m.NUM_TASA_ESPECIAL_MV
                            AND t.STR_FECHA_VIGENCIA = m.STR_FECHA_VIGENCIA AND t.STR_ESTADO = m.STR_ESTADO)
        ORDER BY m.NUM_FILA;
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
