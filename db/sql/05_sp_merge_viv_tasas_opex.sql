-- SP por alinear con SP_MERGE_VIV_FACTOR_AJUSTE_FTP (su script NO esta disponible; solo se sigue el patron SP_MERGE_<...>).
-- Cargue masivo con REEMPLAZO TOTAL, todo o nada (una transaccion). Entrada: JSON (OPENJSON), elegido en lugar de
-- un parametro con valores de tabla porque pyodbc lo envia como un solo texto sin crear un tipo de tabla en la base.
-- Formato (claves = columnas fisicas): [{"STR_SEGMENTO":"..","STR_LINEA":"..","NUM_RANGO_PLAZO_INFERIOR":60,
--   "NUM_RANGO_MONTO_INFERIOR":0,"NUM_OPEX_EA":12.5}, ...]
-- Patron de SP_MERGE_TASAS_OPEX segun Kora; su codigo real NO esta disponible: este es codigo propio del sandbox. Sin ejecutar.
-- Revalida en la base (catalogos, duplicados, rangos) como defensa; el caso de uso Python ya valido y da los mensajes finales.
CREATE OR ALTER PROCEDURE ADMMPP_PR.SP_MERGE_VIV_TASAS_OPEX
    @JSON           NVARCHAR(MAX),
    @USUARIO        VARCHAR(100),
    @NOMBRE_ARCHIVO VARCHAR(260) = NULL,
    @PRODUCTO       VARCHAR(30)  = 'VIVIENDA'
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;
    DECLARE @msg NVARCHAR(2048), @ahora DATETIME2(0) = SYSUTCDATETIME(), @anteriores INT, @nuevos INT;
    BEGIN TRY
        IF @JSON IS NULL OR ISJSON(@JSON) <> 1 THROW 50001, 'El contenido a cargar no es un JSON valido.', 1;

        CREATE TABLE #NUEVO (
            STR_SEGMENTO VARCHAR(100) NOT NULL, STR_LINEA VARCHAR(100) NOT NULL,
            NUM_RANGO_PLAZO_INFERIOR INT NOT NULL, NUM_RANGO_MONTO_INFERIOR BIGINT NOT NULL, NUM_OPEX_EA DECIMAL(9,4) NOT NULL);
        INSERT INTO #NUEVO
        SELECT STR_SEGMENTO, STR_LINEA, NUM_RANGO_PLAZO_INFERIOR, NUM_RANGO_MONTO_INFERIOR, NUM_OPEX_EA
        FROM OPENJSON(@JSON) WITH (
            STR_SEGMENTO VARCHAR(100) '$.STR_SEGMENTO', STR_LINEA VARCHAR(100) '$.STR_LINEA',
            NUM_RANGO_PLAZO_INFERIOR INT '$.NUM_RANGO_PLAZO_INFERIOR', NUM_RANGO_MONTO_INFERIOR BIGINT '$.NUM_RANGO_MONTO_INFERIOR',
            NUM_OPEX_EA DECIMAL(9,4) '$.NUM_OPEX_EA');
        SET @nuevos = (SELECT COUNT(*) FROM #NUEVO);
        IF @nuevos = 0 THROW 50002, 'El archivo no trae registros.', 1;

        IF EXISTS (SELECT 1 FROM #NUEVO WHERE NUM_RANGO_PLAZO_INFERIOR < 0 OR NUM_RANGO_MONTO_INFERIOR < 0 OR NUM_OPEX_EA < 0 OR NUM_OPEX_EA > 100)
            THROW 50003, 'Hay valores fuera de rango.', 1;

        SELECT TOP (1) @msg = CONCAT('El registro que intenta cargar ya existe para la llave ',
                                     STR_SEGMENTO, ' - ', STR_LINEA, ' - ', NUM_RANGO_PLAZO_INFERIOR, ' - ', NUM_RANGO_MONTO_INFERIOR)
        FROM #NUEVO GROUP BY STR_SEGMENTO, STR_LINEA, NUM_RANGO_PLAZO_INFERIOR, NUM_RANGO_MONTO_INFERIOR HAVING COUNT(*) > 1
        ORDER BY STR_SEGMENTO, STR_LINEA, NUM_RANGO_PLAZO_INFERIOR, NUM_RANGO_MONTO_INFERIOR;
        IF @msg IS NOT NULL THROW 50004, @msg, 1;   -- mensaje S0 (pendiente de validacion del negocio)

        -- Catalogos contra las tablas (no listas fijas). El plazo se valida contra TBL_VIV_PRODUCTO_PLAZOS del @PRODUCTO.
        IF EXISTS (SELECT 1 FROM #NUEVO n WHERE NOT EXISTS (SELECT 1 FROM ADMMPP.TBL_SEGMENTOS s WHERE s.STR_NOMBRE = n.STR_SEGMENTO AND s.BLN_ACTIVO = 1))
            THROW 50005, 'Hay segmentos que no existen en TBL_SEGMENTOS.', 1;
        IF EXISTS (SELECT 1 FROM #NUEVO n WHERE NOT EXISTS (SELECT 1 FROM ADMMPP.TBL_VIV_LINEAS_CREDITO l WHERE l.STR_NOMBRE = n.STR_LINEA AND l.BLN_ACTIVO = 1))
            THROW 50006, 'Hay lineas que no existen en TBL_VIV_LINEAS_CREDITO.', 1;
        IF EXISTS (SELECT 1 FROM #NUEVO n WHERE NOT EXISTS (SELECT 1 FROM ADMMPP.TBL_VIV_PRODUCTO_PLAZOS p
                   WHERE p.STR_PRODUCTO = @PRODUCTO AND p.NUM_PLAZO = n.NUM_RANGO_PLAZO_INFERIOR AND p.BLN_ACTIVO = 1))
            THROW 50007, 'Hay plazos que no existen en TBL_VIV_PRODUCTO_PLAZOS.', 1;

        BEGIN TRANSACTION;
            SET @anteriores = (SELECT COUNT(*) FROM ADMMPP.TBL_VIV_TASAS_OPEX);
            DELETE FROM ADMMPP.TBL_VIV_TASAS_OPEX;
            -- Se guarda la escritura canonica del catalogo (la colacion por defecto no distingue mayusculas)
            INSERT INTO ADMMPP.TBL_VIV_TASAS_OPEX
                (STR_SEGMENTO, STR_LINEA, NUM_RANGO_PLAZO_INFERIOR, NUM_RANGO_MONTO_INFERIOR, NUM_OPEX_EA, DTM_FECHA_CARGUE, STR_USUARIO_CARGUE)
            SELECT s.STR_NOMBRE, l.STR_NOMBRE, n.NUM_RANGO_PLAZO_INFERIOR, n.NUM_RANGO_MONTO_INFERIOR, n.NUM_OPEX_EA, @ahora, @USUARIO
            FROM #NUEVO n
            JOIN ADMMPP.TBL_SEGMENTOS s ON s.STR_NOMBRE = n.STR_SEGMENTO
            JOIN ADMMPP.TBL_VIV_LINEAS_CREDITO l ON l.STR_NOMBRE = n.STR_LINEA;
            INSERT INTO ADMMPP.TBL_VIV_AUDITORIA_TASAS_OPEX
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
