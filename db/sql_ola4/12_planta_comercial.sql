-- HU TO_116. SANDBOX, SIN EJECUTAR. Reales (codigo no disponible): SP_INSERT_PLANTA_COMERCIAL y SP_GET_PLANTA_COMERCIAL:
-- ESTE SCRIPT NO LOS MODIFICA. El rechazo de Codigo duplicado en el archivo lo hace el SP real SP_INSERT_PLANTA_COMERCIAL con el mensaje
-- "El archivo contiene códigos comerciales duplicados." (mensaje real, confirmado por Kora). El SP de abajo es un SUSTITUTO DE SANDBOX
-- de ese SP (su script y su firma reales no estan disponibles): reproduce ese mensaje y sigue el contrato y los pasos de
-- SP_MERGE_VIV_FACTOR_AJUSTE_FTP. Una defensa opcional en la base (indice unico sobre el Codigo normalizado) queda como PROPUESTA en docs/ola4.
-- Estandar MPP: tabla en ADMMPP, vista y SP en ADMMPP_PR, columnas con prefijo de tipo, nombres <= 30, vista sin TOP.
-- STR_USUARIO_COMERCIAL_ORIGINDR: USUARIO_COMERCIAL_ORIGINADOR llevaria 32 caracteres con el prefijo; se quitaron las dos ultimas
-- vocales de ORIGINADOR (de derecha a izquierda: O, A) para quedar en 30.
IF OBJECT_ID('ADMMPP.TBL_PLANTA_COMERCIAL', 'U') IS NULL
    CREATE TABLE ADMMPP.TBL_PLANTA_COMERCIAL (
        NUM_ID_PLANTA_COMERCIAL INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_PLANTA_COMERCIAL PRIMARY KEY,
        STR_CODIGO VARCHAR(50) NOT NULL, STR_USUARIO_COMERCIAL_ORIGINDR VARCHAR(100) NULL, STR_ZONA_COMERCIAL VARCHAR(100) NULL,
        DTM_FECHA_CARGUE DATETIME2(0) NOT NULL, STR_USUARIO_CARGUE VARCHAR(100) NOT NULL);
GO
-- Vista de la grilla: sin TOP ni ORDER BY (el repositorio ordena por zona comercial ascendente, desempate por orden de cargue)
CREATE OR ALTER VIEW ADMMPP_PR.VW_PLANTA_COMERCIAL AS
SELECT NUM_ID_PLANTA_COMERCIAL, STR_CODIGO, STR_USUARIO_COMERCIAL_ORIGINDR, STR_ZONA_COMERCIAL, DTM_FECHA_CARGUE, STR_USUARIO_CARGUE
FROM ADMMPP.TBL_PLANTA_COMERCIAL;
GO
-- SP_MERGE_PLANTA_COMERCIAL: SUSTITUTO DE SANDBOX de SP_INSERT_PLANTA_COMERCIAL (real, NO modificado, script y firma no disponibles).
-- Sigue el patron documentado de SP_MERGE_VIV_FACTOR_AJUSTE_FTP (contrato de salida y pasos en orden). SQL escrito y NO ejecutado.
--  * @items_json: arreglo JSON con propiedades PascalCase: Codigo, UsuarioComercialOriginador, ZonaComercial, UserName, ProcessedDate.
--  * @truncate = 1 -> reemplazo total (lo usa el cargue de la HU); 0 -> solo agrega los codigos que no existen.
--  * Salida SIEMPRE una fila: ok, message, insertados, actualizados, afectados. Error: ok = 0, message y contadores NULL.
--    Exito: ok = 1, message NULL. Las validaciones no lanzan errores: SELECT + RETURN.
--  * Duplicado en el archivo (paso 10, criterio 1): mensaje REAL del SP existente, sin llave ni filas:
--    "El archivo contiene códigos comerciales duplicados." (NO es el formato S0 v2: este SP ya existe). El Codigo se compara sin
--    distinguir mayusculas ni espacios (S116-1).
--  * Pasos 5 a 9 NO APLICAN (sin rangos, sin catalogos, sin plazos; la zona no se valida contra catalogo, Q-116-3). Paso 11 NO APLICA:
--    el mensaje de duplicado contra la tabla del SP real no esta documentado y el cargue de la HU reemplaza todo (Q-116-1); con
--    @truncate = 0 el paso 13 omite en silencio los codigos que ya existen.
--  * Auditoria de cargues: la hace el repositorio (app-side); este SP no audita.
CREATE OR ALTER PROCEDURE ADMMPP_PR.SP_MERGE_PLANTA_COMERCIAL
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

    -- 2. Staging #src (prefijo de tipo; JSON en PascalCase).
    CREATE TABLE #src (
        NUM_FILA                       INT IDENTITY(1,1) NOT NULL,
        STR_CODIGO                     NVARCHAR(50)  NULL,
        STR_USUARIO_COMERCIAL_ORIGINDR NVARCHAR(100) NULL,
        STR_ZONA_COMERCIAL             NVARCHAR(100) NULL,
        STR_USUARIO                    NVARCHAR(100) NOT NULL,
        DTM_FECHA                      DATETIME2(3)  NOT NULL
    );
    INSERT INTO #src (STR_CODIGO, STR_USUARIO_COMERCIAL_ORIGINDR, STR_ZONA_COMERCIAL, STR_USUARIO, DTM_FECHA)
    SELECT NULLIF(LTRIM(RTRIM(j.Codigo)), ''),
           NULLIF(LTRIM(RTRIM(j.UsuarioComercialOriginador)), ''),
           NULLIF(LTRIM(RTRIM(j.ZonaComercial)), ''),
           COALESCE(NULLIF(LTRIM(RTRIM(j.UserName)), ''), SUSER_SNAME()),
           COALESCE(TRY_CONVERT(DATETIME2(3), j.ProcessedDate), SYSDATETIME())
    FROM OPENJSON(@items_json) WITH (
        Codigo                     NVARCHAR(50)  '$.Codigo',
        UsuarioComercialOriginador NVARCHAR(100) '$.UsuarioComercialOriginador',
        ZonaComercial              NVARCHAR(100) '$.ZonaComercial',
        UserName                   NVARCHAR(100) '$.UserName',
        ProcessedDate              NVARCHAR(40)  '$.ProcessedDate'
    ) j;

    -- 3. Archivo sin registros
    IF NOT EXISTS (SELECT 1 FROM #src)
    BEGIN
        SELECT CAST(0 AS BIT) AS ok, N'No se encontraron registros para procesar.' AS message,
               CAST(NULL AS INT) AS insertados, CAST(NULL AS INT) AS actualizados, CAST(NULL AS INT) AS afectados;
        RETURN;
    END;

    -- 4. Obligatorios (la celda vacia es error)
    IF EXISTS (SELECT 1 FROM #src WHERE STR_CODIGO IS NULL OR STR_USUARIO_COMERCIAL_ORIGINDR IS NULL OR STR_ZONA_COMERCIAL IS NULL)
    BEGIN
        SELECT CAST(0 AS BIT) AS ok,
               N'Verifique los campos obligatorios: Código del comercial, Usuario comercial originador y Zona comercial.' AS message,
               CAST(NULL AS INT) AS insertados, CAST(NULL AS INT) AS actualizados, CAST(NULL AS INT) AS afectados;
        RETURN;
    END;

    -- 5 a 9. NO APLICAN (sin rangos, catalogos ni plazos). #src_mapped = #src mas STR_CODIGO_NORMALIZADO (llave de comparacion, S116-1).
    SELECT s.NUM_FILA, s.STR_CODIGO,
           UPPER(REPLACE(REPLACE(REPLACE(s.STR_CODIGO, N' ', N''), NCHAR(9), N''), NCHAR(160), N'')) AS STR_CODIGO_NORMALIZADO,
           s.STR_USUARIO_COMERCIAL_ORIGINDR, s.STR_ZONA_COMERCIAL, s.STR_USUARIO, s.DTM_FECHA
    INTO #src_mapped
    FROM #src s;

    -- 10. Duplicados dentro del archivo: GROUP BY sobre el Codigo normalizado. Mensaje REAL del SP existente.
    IF EXISTS (SELECT 1 FROM #src_mapped GROUP BY STR_CODIGO_NORMALIZADO HAVING COUNT(*) > 1)
    BEGIN
        SELECT CAST(0 AS BIT) AS ok, N'El archivo contiene códigos comerciales duplicados.' AS message,
               CAST(NULL AS INT) AS insertados, CAST(NULL AS INT) AS actualizados, CAST(NULL AS INT) AS afectados;
        RETURN;
    END;

    -- 11. Duplicados contra la tabla: NO APLICA (ver cabecera)

    -- 12 a 14. Transaccion, insercion y salida
    BEGIN TRY
        BEGIN TRANSACTION;
        IF @truncate = 1 TRUNCATE TABLE ADMMPP.TBL_PLANTA_COMERCIAL;   -- solo despues de pasar todas las validaciones

        -- 13. Insertar (NOT EXISTS sobre el Codigo normalizado), en el orden del archivo
        INSERT INTO ADMMPP.TBL_PLANTA_COMERCIAL
            (STR_CODIGO, STR_USUARIO_COMERCIAL_ORIGINDR, STR_ZONA_COMERCIAL, DTM_FECHA_CARGUE, STR_USUARIO_CARGUE)
        SELECT m.STR_CODIGO, m.STR_USUARIO_COMERCIAL_ORIGINDR, m.STR_ZONA_COMERCIAL, CAST(m.DTM_FECHA AS DATETIME2(0)), m.STR_USUARIO
        FROM #src_mapped m
        WHERE NOT EXISTS (SELECT 1 FROM ADMMPP.TBL_PLANTA_COMERCIAL t
                          WHERE UPPER(REPLACE(REPLACE(REPLACE(t.STR_CODIGO, N' ', N''), NCHAR(9), N''), NCHAR(160), N'')) = m.STR_CODIGO_NORMALIZADO)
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
