-- Cargue masivo con REEMPLAZO TOTAL, todo o nada (una transaccion). Entrada: JSON (OPENJSON), elegido en lugar de
-- un parametro con valores de tabla porque pyodbc lo envia como un solo texto sin crear un tipo de tabla en la base.
-- Formato: [{"SEGMENTO":"..","LINEA":"..","RANGO_PLAZO_INFERIOR":60,"RANGO_MONTO_INFERIOR":0,"OPEX_EA":12.5}, ...]
-- Patron de SP_MERGE_TASAS_OPEX segun Kora; su codigo real NO esta disponible: este es codigo propio del sandbox. Sin ejecutar.
-- Revalida en la base (catalogos, duplicados, rangos) como defensa; el caso de uso Python ya valido y da los mensajes finales.
CREATE OR ALTER PROCEDURE ADMMPP_PR.SP_MERGE_OPEX_VIVIENDA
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
            SEGMENTO VARCHAR(100) NOT NULL, LINEA VARCHAR(100) NOT NULL,
            RANGO_PLAZO_INFERIOR INT NOT NULL, RANGO_MONTO_INFERIOR BIGINT NOT NULL, OPEX_EA DECIMAL(9,4) NOT NULL);
        INSERT INTO #NUEVO
        SELECT SEGMENTO, LINEA, RANGO_PLAZO_INFERIOR, RANGO_MONTO_INFERIOR, OPEX_EA
        FROM OPENJSON(@JSON) WITH (
            SEGMENTO VARCHAR(100) '$.SEGMENTO', LINEA VARCHAR(100) '$.LINEA',
            RANGO_PLAZO_INFERIOR INT '$.RANGO_PLAZO_INFERIOR', RANGO_MONTO_INFERIOR BIGINT '$.RANGO_MONTO_INFERIOR',
            OPEX_EA DECIMAL(9,4) '$.OPEX_EA');
        SET @nuevos = (SELECT COUNT(*) FROM #NUEVO);
        IF @nuevos = 0 THROW 50002, 'El archivo no trae registros.', 1;

        IF EXISTS (SELECT 1 FROM #NUEVO WHERE RANGO_PLAZO_INFERIOR < 0 OR RANGO_MONTO_INFERIOR < 0 OR OPEX_EA < 0 OR OPEX_EA > 100)
            THROW 50003, 'Hay valores fuera de rango.', 1;

        SELECT TOP (1) @msg = CONCAT('El registro que intenta cargar ya existe para la llave ',
                                     SEGMENTO, ' - ', LINEA, ' - ', RANGO_PLAZO_INFERIOR, ' - ', RANGO_MONTO_INFERIOR)
        FROM #NUEVO GROUP BY SEGMENTO, LINEA, RANGO_PLAZO_INFERIOR, RANGO_MONTO_INFERIOR HAVING COUNT(*) > 1
        ORDER BY SEGMENTO, LINEA, RANGO_PLAZO_INFERIOR, RANGO_MONTO_INFERIOR;
        IF @msg IS NOT NULL THROW 50004, @msg, 1;   -- mensaje S0 (pendiente de validacion del negocio)

        -- Catalogos contra las tablas (no listas fijas). El plazo se valida contra PRODUCTO_PLAZOS del @PRODUCTO.
        IF EXISTS (SELECT 1 FROM #NUEVO n WHERE NOT EXISTS (SELECT 1 FROM ADMMPP.SEGMENTOS s WHERE s.NOMBRE = n.SEGMENTO AND s.ACTIVO = 1))
            THROW 50005, 'Hay segmentos que no existen en SEGMENTOS.', 1;
        IF EXISTS (SELECT 1 FROM #NUEVO n WHERE NOT EXISTS (SELECT 1 FROM ADMMPP.LINEAS_CREDITO l WHERE l.NOMBRE = n.LINEA AND l.ACTIVO = 1))
            THROW 50006, 'Hay lineas que no existen en LINEAS_CREDITO.', 1;
        IF EXISTS (SELECT 1 FROM #NUEVO n WHERE NOT EXISTS (SELECT 1 FROM ADMMPP.PRODUCTO_PLAZOS p
                   WHERE p.PRODUCTO = @PRODUCTO AND p.PLAZO = n.RANGO_PLAZO_INFERIOR AND p.ACTIVO = 1))
            THROW 50007, 'Hay plazos que no existen en PRODUCTO_PLAZOS.', 1;

        BEGIN TRANSACTION;
            SET @anteriores = (SELECT COUNT(*) FROM ADMMPP.TBL_OPEX_VIVIENDA);
            DELETE FROM ADMMPP.TBL_OPEX_VIVIENDA;
            -- Se guarda la escritura canonica del catalogo (la colacion por defecto no distingue mayusculas)
            INSERT INTO ADMMPP.TBL_OPEX_VIVIENDA
                (SEGMENTO, LINEA, RANGO_PLAZO_INFERIOR, RANGO_MONTO_INFERIOR, OPEX_EA, FECHA_CARGUE, USUARIO_CARGUE)
            SELECT s.NOMBRE, l.NOMBRE, n.RANGO_PLAZO_INFERIOR, n.RANGO_MONTO_INFERIOR, n.OPEX_EA, @ahora, @USUARIO
            FROM #NUEVO n
            JOIN ADMMPP.SEGMENTOS s ON s.NOMBRE = n.SEGMENTO
            JOIN ADMMPP.LINEAS_CREDITO l ON l.NOMBRE = n.LINEA;
            INSERT INTO ADMMPP.TBL_AUDITORIA_OPEX_VIVIENDA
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
